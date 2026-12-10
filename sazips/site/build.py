"""Build the site's pages from the engine's verdicts. So far: a month's front page, a receipt for each zip it flags,
a zip's brief with its map, the methods page, the questions page and the site's not-found page.

    python -m sazips.site <offenses.csv> <areas.csv> <YYYY-MM> --pulled <YYYY-MM-DD> [--out build] [--latest]
                          [--types <types.csv> --reports <reports.csv>]
                          [--groups <groups.csv> --calls <calls.csv> --kinds <kinds.csv> --waits <waits.csv>
                           --outcomes <outcomes.csv> --starts <starts.csv> [--city-types <city-types.csv>]
                           [--city-waits <city-waits.csv>] [--briefs ZIP ...] [--has-brief ZIP ...]]

Nothing here computes a figure or words a sentence. The rule is in
sazips/rules.py, the sentences are picked and filled by sazips/sentences.py,
and this module lays them out with a template. It needs Jinja2.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import sys
import urllib.parse
from fractions import Fraction
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup, escape

from .. import areas as areas_module
from .. import brief as brief_module
from .. import corrections as corrections_module
from .. import counts as counts_module
from .. import coverage as coverage_module
from .. import edition, months, outcomes, rules, sentences, starts, waits
from .. import methods as methods_module
from .. import questions as questions_module
from . import copies, maps
from . import data as data_module

HERE = Path(__file__).parent
REPOSITORY = HERE.parent.parent
LOGO = REPOSITORY / "design" / "logo"
FONTS = ("fraunces/files/fraunces-latin-opsz-normal.woff2", "newsreader/files/newsreader-latin-opsz-normal.woff2",
         "newsreader/files/newsreader-latin-opsz-italic.woff2", "libre-franklin/files/libre-franklin-latin-wght-normal.woff2")
ICONS = ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "icon-192.png", "icon-512.png")
# The one picture every shared link's card shows, at the top of the site: the mark, the name and the site's line
# (scripts/mkshare.py), one cut for each language. A picture for each page is a later version.
SHARE = "share.png"
SITES = {"en": "https://sazips.com", "es": "https://es.sazips.com"}     # each language is a site of its own (the spec, "A site of its own")
SITE = SITES["en"]
SCALE = 80     # on a range bar, the larger of this month's count and the top of the usual range sits at 80%
TALL = 56      # the small chart's tallest month, in px
CHART = 110    # the receipt chart's tallest month, in px
BRIEF_CHART = 119   # a brief's chart of 25 months: its tallest month, in px
BRIEF_MONTHS = 24   # that chart starts this many months back, so it ends on the same month two years on
HOUR_CHART = 100    # the chart of waits by hour: its slowest hour, in px
AXIS_HOURS = (0, 6, 12, 18, 23)
MARK = ("\x02", "\x03")   # set around a word in a sentence that the page puts in bold; neither can occur in a sentence

# Where the city keeps what a receipt points to. docs/spec.md, Look further, lists these.
OFFENSES_RESOURCE = "f36bb931-8fb4-481c-83d9-a3589108bb20"
CALLS_RESOURCE = "9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5"
QUERY = "https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql="
DATASET = "https://data.sanantonio.gov/dataset/sapd-offenses"
CALLS_DATASET = "https://data.sanantonio.gov/dataset/sapd-calls-for-service"
OPEN_DATA = "https://data.sanantonio.gov/"
LICENSE = "CC BY"     # the city's license for both files, as every page's source line says: a data file gives it by itself too
CONTACT = "contact@sazips.com"      # the project's address: the only one on the site, and never a person's own
# Where the code can be read. Set with the launch, by the owner's choice of December 8, 2026: the repository is public
# from that day, and the About page says so. Until then this was None and no page linked it.
CODE = "https://github.com/MrZoller/sa-zips"
TOGETHER = 25      # on a methods example, two marks closer than this share of the bar are labelled together
# Room for an example's labels, in percent of the narrowest bar: half the width of a month's label ("Sep 12.9"), and where
# the usual range's label may be centred when the flag line's label is at the start. An example said to two decimals has
# wider labels. No month on file needs three decimals; scripts/check_examples.py would say if one did and this fell short.
UNDER_ROOM = {1: 10, 2: 12}
USUAL_ROOM = {1: (56, 75), 2: (62, 73)}
SUBSTATION = "https://www.sa.gov/Directory/Departments/SAPD/About/Substations/"
# The files' Downtown area has no confirmed page on the city's site, so it has no link here.
SUBSTATIONS = {"CENTRAL": "Central", "EAST": "East", "NORTH": "North", "PRUE": "Northwest-Prue", "SOUTH": "South", "WEST": "West"}
LOOKUP = "https://gis.sanantonio.gov/mycouncilmember/default.html"
DASHBOARD = "https://www.sa.gov/Directory/Departments/SAPD/Transparency-Open-Data/Police-Response-Dashboard"
# The page the host serves, with "not found", for an address the site has no page for. Cloudflare Pages looks for
# this name at the top of the site, and without it answers every wrong address with the first page.
CORRECTIONS = "corrections"     # the corrections log, and beside it the file each entry links to
METHODS, QUESTIONS, ABOUT = "methods", "questions", "about"     # the site's other pages: each has its copy as text at <name>.txt
# The revision notes the log is written from: the checkout's own record, which only a merged pull request changes.
REVISIONS = REPOSITORY / "published" / "revisions"
# The log's entries written by hand, a correction or a rule change: one file each, merged by the owner.
ENTRIES = REPOSITORY / "published" / "entries"
NOT_FOUND = "404.html"
TOP = "/"           # the top of the site, for a page that can be served at any address
INDEX = "llms.txt"  # the index for agents, at the top of the site: the name is a convention, and nothing depends on it


# ------------------------------------------------------------------ addresses
# A zip's brief is /<zip>/<month>, as the spec says. The others are set here for the first time.

def front_address(month: str) -> str:
    return f"{month}/"


def brief_address(zip_code: str, month: str) -> str:
    return f"{zip_code}/{month}"


def receipt_address(zip_code: str, month: str) -> str:
    return f"{zip_code}/{month}/offenses"


def calls_receipt_address(zip_code: str, month: str) -> str:
    """The receipt for a zip's calls, when the rule flags them: beside the one for its reported crime."""
    return f"{zip_code}/{month}/calls"


def city_receipt_address(month: str) -> str:
    """The receipt for the whole city's reported crime, in a month when the rule flags its total: beside the month's front page."""
    return f"{month}/offenses"


def kind_slug(city_name: str) -> str:
    """One kind of call as part of an address: the city's own name for it, in lower case, with a hyphen for whatever is
    not a letter or a digit. "Shot Fired/Heard" is shot-fired-heard. The city's name, not the site's plain one: a plain
    name can be reworded, and an address must not move."""
    return re.sub(r"[^a-z0-9]+", "-", city_name.lower()).strip("-")


def kind_receipt_address(zip_code: str, month: str, city_name: str) -> str:
    """The receipt for one kind of call in a zip, when the rule flags it: under the address of the one for the zip's calls."""
    return f"{calls_receipt_address(zip_code, month)}/{kind_slug(city_name)}"


def all_zips_address(month: str) -> str:
    return f"{month}/zips"


def all_zips_link(words: sentences.Words, judged: int, month: str, root: str) -> dict:
    """The link to the list of every zip, in the front page's own words: "See all 51 zips". In a month with no flagged
    zip that list is the month's receipt, so a page that would open a zip's receipt opens it."""
    return {"href": root + all_zips_address(month), "label": words.raw("ui.front.box_all_link").format(judged=words.count(judged))}


def site_addresses(at: str, site: str = SITE) -> dict:
    """The addresses every page's data file gives, each in full: the page at `at`, its copy as text, and the site's
    corrections log and methods page, with the license of the city's files. `site` is the address of the site the page
    is built for, which is its language's own."""
    return {"page": f"{site}/{at}", "text": f"{site}/{at}.txt", "license": LICENSE, "corrections": f"{site}/{CORRECTIONS}", "methods": f"{site}/{METHODS}"}


def locator_address(zip_code: str) -> str:
    """A zip's map is the same picture every month, so it has one address."""
    return f"{zip_code}/map.svg"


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


def long_chart(series: dict, v: rules.Verdict, first: str, tall: int = BRIEF_CHART) -> dict:
    """A brief's chart of months: two years to this month, or back to the first month on record, with the usual range across it."""
    span = months.span(max(first, months.shift(v.this.month, -BRIEF_MONTHS)), v.this.month)
    rates = [Fraction(int(series.get(m, 0)), months.days_in(m)) for m in span]
    top = max(rates) or Fraction(1)
    at = lambda rate: int(rate / top * tall + Fraction(1, 2))
    middle = months.shift(v.this.month, -12)
    return {"bars": [{"height": at(rate), "now": m in (v.last.month, v.this.month)} for m, rate in zip(span, rates)],
            "band_bottom": at(v.low_per_day), "band_height": at(v.high_per_day) - at(v.low_per_day),
            "months": [span[0]] + ([middle] if span[0] < middle else []) + [v.this.month],
            # The two newest bars are red or navy only when what the chart counts is unusually high or low: each chart by its own count.
            "side": v.status if v.flagged else None}


def hour_bars(by_hour: dict, tall: int = HOUR_CHART) -> list:
    """Typical wait by hour of the call, as heights in px. An hour with too few timed calls has no bar."""
    slowest = sentences.slowest_hour(by_hour)
    if slowest is None:
        return []
    top = by_hour[slowest].median
    return [{"height": 0 if by_hour[hour].median is None else int(Fraction(by_hour[hour].median, top) * tall + Fraction(1, 2)),
             "slowest": hour == slowest} for hour in sorted(by_hour)]


def bold(text: str) -> Markup:
    """A sentence with the words between the two marks set in bold."""
    return Markup(str(escape(text)).replace(MARK[0], "<strong>").replace(MARK[1], "</strong>"))


def records_address(zip_code: str, first: str, last: str) -> str:
    """The city's own query for a zip's offense records from the first day of one month to the last day of another."""
    sql = (f"SELECT * FROM \"{OFFENSES_RESOURCE}\" WHERE \"Zip_Code\"='{zip_code}' AND \"Report_Date\">='{first}-01' "
           f"AND \"Report_Date\"<'{months.shift(last, 1)}-01'")
    return QUERY + urllib.parse.quote(sql, safe="*")


def calls_records_address(zip_code: str, first: str, last: str) -> str:
    """The city's own query for a zip's call records from the first day of one month to the last day of another."""
    sql = (f"SELECT * FROM \"{CALLS_RESOURCE}\" WHERE \"Postal_Code\"='{zip_code}' AND \"Response_Date\">='{first}-01' "
           f"AND \"Response_Date\"<'{months.shift(last, 1)}-01'")
    return QUERY + urllib.parse.quote(sql, safe="*")


def city_records_address(first: str, last: str) -> str:
    """The city's own query for every offense record from the first day of one month to the last day of another, in any zip or none."""
    sql = f"SELECT * FROM \"{OFFENSES_RESOURCE}\" WHERE \"Report_Date\">='{first}-01' AND \"Report_Date\"<'{months.shift(last, 1)}-01'"
    return QUERY + urllib.parse.quote(sql, safe="*")


OFFENSES_TABLE = "86d6f03f-939a-447b-885b-1899e54ac16b"     # the city's own table of the offenses file: a view of the file, by the city's id for it


def table_address(zip_code: str | None, first: str, last: str) -> str:
    """The city's own table of offense records, set to one zip, or to every zip with None, from the first day of one
    month to the last day of another: the same records as `records_address`, as rows a person can read and sort, under
    the city's own count of them.

    The table takes one value at a time and no range, so every day is named: about 950 characters for a month and
    1,700 for two. Tried December 3, 2026 for one month and for two, for one zip and for the whole city: each time
    the table's count was the query's. Only the offenses file can be set this way. The calls file keeps the time of
    day in the same field as the date, so no value names a day of it."""
    days = [f"{month}-{day:02d}" for month in months.span(first, last) for day in range(1, months.days_in(month) + 1)]
    filters = "|".join(([f"Zip_Code:{zip_code}"] if zip_code else []) + [f"Report_Date:{day}" for day in days])
    return f"{DATASET}/resource/{OFFENSES_RESOURCE}/view/{OFFENSES_TABLE}?filters={urllib.parse.quote(filters, safe=':')}"


ROWS_MAX = 32_000   # the most records the city's service gives one question; past that it cuts the answer off and the page it shows does not say so


def openable(count: int) -> int:
    """The number of records a button says it opens, refused when the city's service would not give them all.

    Tried December 3, 2026: asked for three months of the whole city's offenses, 41,845 records, the service gave 32,000.
    The most any button on the site opens is the city's two months, about 21,000 to 25,000. A button that promised more
    than the service gives would be a claim the reader cannot check, so the site is not built with one."""
    if count > ROWS_MAX:
        raise ValueError(f"a button would open {count:,} records at the city, and its service gives at most {ROWS_MAX:,} to one question")
    return count


def kind_records_address(zip_code: str, city_name: str, first: str, last: str) -> str:
    """The city's own query for a zip's records of one kind of call, from the first day of one month to the last day of
    another. The city's firewall passes a kind's name with a slash, a hyphen or brackets in it: tried December 2, 2026."""
    if "'" in city_name:
        raise ValueError(f"the kind of call {city_name!r} has a quote in its name, which the city's query cannot hold as written")
    sql = (f"SELECT * FROM \"{CALLS_RESOURCE}\" WHERE \"Postal_Code\"='{zip_code}' AND \"Problem\"='{city_name}' "
           f"AND \"Response_Date\">='{first}-01' AND \"Response_Date\"<'{months.shift(last, 1)}-01'")
    return QUERY + urllib.parse.quote(sql, safe="*")


def featured(ed: edition.Edition) -> str | None:
    """The flagged zip whose receipt the front page leads into: the one with the most records behind it."""
    return min(ed.flagged, key=lambda z: (-ed.zips[z].this.count, z)) if ed.flagged else None


def drawn(logo: Path, language: str, name: str) -> Path:
    """Where a picture with words in it is kept: the dated postmark, which names its month, and the picture a shared
    link's card shows, which says the site's line. English, the original, is in the folder of the mark itself, and each
    other language in a folder of its own there, under its code. A picture with no words in it is the same file for
    every language."""
    return Path(logo) / name if language == "en" else Path(logo) / language / name


def postmark(month: str, logo: Path, language: str = "en") -> str:
    """The inside of the dated postmark for a month, to set in the masthead, with the month as the language writes it."""
    path = drawn(logo, language, f"postmark-{month}.svg")
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: draw it with scripts/mkmark.py")
    inner = re.search(r"<svg[^>]*>(.*)</svg>", path.read_text(encoding="utf-8"), re.S).group(1)
    return re.sub(r"<title>.*?</title>", "", inner, flags=re.S).strip()


def front_context(counts, areas: dict, month: str, pulled: str, words: sentences.Words, logo: Path = LOGO, root: str = "../",
                  map_src: str = "map.svg", briefed=None, editions=None, called=None) -> dict:
    """Everything the front page's template is given. `root` is the way from the page to the top of the site.

    `editions` names every edition the site has, for the month picker. Without it the picker lists the months the counts
    hold that the rule can judge, which is every edition only when the counts run to the newest: an edition built from
    counts cut at its own month must be told the months after it, or its picker cannot leave for one.

    `briefed` names every zip the site has a brief for, when that is not every zip: a row that would open a brief is a
    link only for one of them, as a bordering zip's name is on a brief's map. A flagged zip's row opens its receipt,
    which every flagged zip has.

    The page answers a reader who types a zip that has no brief (`no_brief`). `called` names every zip with a call on
    file, which it needs to tell a zip with calls and no offenses from one the city's files hold nothing for.
    """
    ed = edition.build(counts, month)
    said = sentences.front_page(words, ed)
    ui = words.raw("ui")
    name, year = words.month(month), months.split(month)[0]
    shapes = maps.load_shapes()
    has_brief = lambda zip_code: briefed is None or zip_code in briefed

    def row(zip_code: str, line: sentences.Line, receipt: bool) -> dict:
        v = ed.zips[zip_code]
        return {"zip": zip_code, "area": words.area(areas_module.named(areas[zip_code])) if areas.get(zip_code) else "",
                "count": words.number(v.this.count), "note": line.text, "how": receipt,
                "href": root + (receipt_address(zip_code, month) if receipt else brief_address(zip_code, month)) if receipt or has_brief(zip_code) else None,
                # For the copy as text, which says the count with its noun and gives each link's address: a flagged
                # row opens its receipt and any other its brief, as the row itself does.
                "offenses": sentences.offenses(words, v.this.count), "few": False,
                "receipt": root + receipt_address(zip_code, month) if receipt else None,
                "brief": root + brief_address(zip_code, month) if not receipt and has_brief(zip_code) else None,
                **range_bar(v)}

    def counted(zip_code: str, **more) -> dict:
        """A zip's row in the page's data file: its count as a number, and its brief and receipt where the site has them."""
        v = ed.zips[zip_code]
        return data_module.zip_row(zip_code, v, words.area(areas_module.named(areas[zip_code])) if areas.get(zip_code) else None,
                                   f"{site_of(words)}/{brief_address(zip_code, month)}" if has_brief(zip_code) else None,
                                   f"{site_of(words)}/{receipt_address(zip_code, month)}" if v.flagged else None, **more)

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
        judged, every = words.count(len(ed.judged)), all_zips_link(words, len(ed.judged), month, root)
        box = {"label": ui["front"]["box_all"].format(judged=judged), "bars": None, "text": ui["front"]["box_all_text"].format(month=name),
               "link": every["label"], "href": every["href"]}
        legend = [{"swatch": "dot", "label": ui["front"]["legend_outside"].format(month=name)}] if ed.outside else []
        legend.append({"swatch": "normal", "label": ui["front"]["legend_inside"]})

    editions = sorted(editions) if editions else months.span(edition.first_judgeable(counts), counts.last)
    if month not in editions:
        raise ValueError(f"the editions named for the month picker run from {editions[0]} to {editions[-1]} and do not include {month}")
    last_day = f"{month}-{months.days_in(month):02d}"
    # The map draws every zip with a brief. One the month does not judge on reported crime is outlined, not filled:
    # it has too few offenses on file, and the page's count of zips leaves it out.
    few = sorted(set(shapes["zips"]) - set(ed.judged))
    return {
        **shared(words, root), "month": month,
        "title": ui["front"]["title"].format(month=name, year=year),
        "edition": edition_label(words, month),
        "other_language": other_language(words, root, front_address(month)), "translated": translated(words, front_address(month)),
        "postmark": {"label": sentences.postmark_label(words, month), "inner": postmark(month, logo, words.language)},
        "months": [{"href": root + front_address(m), "selected": m == month,
                    "label": edition_label(words, m)} for m in reversed(editions)],
        "headline": said["headline"].text, "city": said["city"].text, "with_city": said["with_city"].text if said["with_city"] else None,
        # Every flag gets a receipt, and the city's own total can be one: the sentence that says so opens it.
        "city_how": {"href": root + city_receipt_address(month), "label": ui["front"]["how_we_know"]} if ed.city.flagged else None,
        "map": {"src": map_src, "alt": said["map_alt"].text, "width": shapes["width"], "height": shapes["height"],
                "svg": maps.front_map({z: ed.zips[z].status for z in ed.flagged}, [] if ed.flagged else ed.outside, shapes, few=few)},
        "legend": legend + ([{"swatch": "few", "label": ui["front"]["legend_few"]}] if few else []), "groups": groups, "bar_caption": ui["front"]["bar_caption"].format(month=name),
        "outside": outside, "box": box, "rest": said["rest"].text,
        # The list of every zip. In a month with no flag the box above is the link to it. In a month with a flag the
        # box opens a receipt, so the link goes under "Everything else", in the same words.
        "all_zips": all_zips_link(words, len(ed.judged), month, root) if lead else None,
        # The zip box: what it says, without leaving the page, to a reader who types a zip that has no brief.
        "no_brief": no_brief(words, ed, month, root, shapes["zips"], briefed, called),
        "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
        "text_href": f"{root}{month}.txt",
        "cite": sentences.cite(words, "front", f"{site_of(words)}/{front_address(month).rstrip('/')}", month),      # how to cite it, in both copies
        # A shared link's card: the month and the headline, then the line on the city. The site's first page is the
        # newest month's front page, drawn from the top of the site, and its card gives the site's own address.
        "card": card(words, sentences.card_front(words, month, said["headline"].text).text, f'{said["city"].text} {sentences.ranking(words)}',
                     f"{site_of(words)}/" if root == "" else f"{site_of(words)}/{front_address(month).rstrip('/')}"),
        # The data file beside the page: the same zips in the same groups, as numbers (sazips/site/data.py).
        "data": data_module.front(words, ed, said, {
            "unusually_high": [counted(z) for z in ed.flagged if ed.zips[z].status == rules.HIGH],
            "unusually_low": [counted(z) for z in ed.flagged if ed.zips[z].status == rules.LOW],
            "no_longer_unusual": [counted(z, reading_last_month=ed.flagged_last_month[z]) for z in said["no_longer"]],
            # Listed on the page only in a month with no flag. The list of every zip has them every month.
            "outside_usual_range": [counted(z) for z in sorted(said["outside"], key=lambda z: (ed.zips[z].status != rules.ABOVE, z))],
        }, {**site_addresses(front_address(month).rstrip("/"), site_of(words)), "offenses_file": DATASET,
            "city_receipt": f"{site_of(words)}/{city_receipt_address(month)}" if ed.city.flagged else None,
            "featured_receipt": f"{site_of(words)}/{receipt_address(lead, month)}" if lead else None,
            "every_zip": {"page": f"{site_of(words)}/{all_zips_address(month)}", "as_text": f"{site_of(words)}/{all_zips_address(month)}.txt",
                          "data": f"{site_of(words)}/{all_zips_address(month)}.json"}}, last_day, pulled, lead),
        "data_href": f"{root}{month}.json",
    }


def credit(words: sentences.Words, root: str, linked: bool = True) -> Markup:
    """The credit in every page's footer. The maker's name opens the About page, which says who he is, and is plain
    words on the About page itself. It opens no other site: the project's address is the one way to reach him."""
    site = words.raw("ui.site")
    name = Markup('<a href="{}">{}</a>').format(root + ABOUT, site["maker"]) if linked else site["maker"]
    return Markup(escape(site["credit"])).format(maker=name)


def no_brief(words: sentences.Words, ed, month: str, root: str, mapped, briefed, called) -> dict:
    """What the front page's zip box needs to answer a reader who types a zip with no brief: the zips it sends on to
    a brief, the zips it answers in place, and the answers, each a sentence with a gap for what was typed.

    A zip gets a brief when the site has a map of it (`mapped`), so every such zip is sent on, with any other the site
    was told has a brief (`briefed`). Why another has none goes by what the city's files hold. With an offense on file
    it has a row in the list of every zip, and no brief because no map of it can be drawn. With calls on file and no
    offense, a brief would have nothing to say of reported crime. With neither, San Antonio police have nothing on file
    there. `called` names every zip with a call on file: not told it, the box answers only the first kind and sends
    the rest on, as it always did, because it cannot say the files hold nothing."""
    on = set(mapped) | set(briefed or ())
    listed = sorted(set(ed.zips) - on)                                   # an offense on file: a row in the list of every zip
    only_calls = None if called is None else sorted(set(called) - set(ed.zips) - on)
    gap = '<span class="typed"></span>'                                  # the script writes the zip the reader typed here
    link = f'<a href="{html.escape(root + all_zips_address(month))}">{html.escape(words.raw("front.zip.list"))}</a>'

    def said(why: str) -> str:
        line = html.escape(sentences.zip_answer(words, why, "\x00", "\x01").text)
        return line.replace("\x00", gap).replace("\x01", link)

    answers = [sentences.NO_MAP] + ([sentences.CALLS_ONLY, sentences.NOTHING] if only_calls is not None else [])
    return {"briefs": " ".join(sorted(on)), "offenses": " ".join(listed), "calls": None if only_calls is None else " ".join(only_calls),
            "answers": [{"why": why.replace("_", "-"), "said": said(why)} for why in answers]}


def card(words: sentences.Words, title: str, description: str, address: str) -> dict:
    """What a page's head says for a shared link's preview card: the title an app shows, the line under it, the
    page's own address and the picture. An app reads these from the page and draws the card itself. The address and
    the picture's are given in full, because an app does not read them from where the page sits."""
    return {"title": title, "description": description, "url": address, "image": f"{site_of(words)}/{SHARE}", "picture": sentences.card_picture(words)}


def site_of(words: sentences.Words) -> str:
    """The address of the site a page is built for. Each language is a site of its own, with the other's addresses."""
    return SITES[words.language]


def other_language(words: sentences.Words, root: str, at: str) -> dict:
    """The link in a page's top strip to the same page in the other language.

    The two are sites of their own, so the link names the other site in full, host and path. A build that is told where
    the other site is served (`--other-site`) links there: a preview of one site opens the preview of the other, and at
    launch each opens the other's own address. Not told, a Spanish page names the English site's own address, and an
    English page's link points under `es/` on its own site, where it opens the not-found page: an English page names
    the Spanish site only in a build that is told it is there, so that no page links a host that does not answer.
    """
    label, code = words.raw("ui.site.other_language"), "es" if words.language == "en" else "en"
    if words.other_site:
        return {"label": label, "code": code, "href": f"{words.other_site}/{at}"}
    if words.language == "en":
        return {"label": label, "code": code, "href": f"{root}es/{at}"}
    return {"label": label, "code": code, "href": f"{SITES['en']}/{at}"}


ADDRESS = re.compile(r"https://[a-z0-9]([a-z0-9.-]*[a-z0-9])?")


def site_address(text: str) -> str:
    """Where a site is served, as a build may be told it: https, a host, and nothing after it. It is written into every
    page as the start of a link, so anything else is refused."""
    if not ADDRESS.fullmatch(text):
        raise argparse.ArgumentTypeError(f"{text!r} is not where a site is served: give https, a host and nothing after it, as in {SITES['es']}")
    return text


def previews_host(text: str) -> str:
    """The host a project serves its previews under, as in sazips.pages.dev: a preview named N is at https://N.<host>.
    Refused when that would not be where a site is served."""
    try:
        site_address(f"https://preview.{text}")
    except argparse.ArgumentTypeError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a host previews are served under: give a host and nothing else, as in sazips.pages.dev") from None
    return text


def site_words(language: str, other_site: str | None = None) -> sentences.Words:
    """The words a site is built from, with where the other language's site is served when the build is told."""
    words = sentences.Words.load(language)
    words.other_site = site_address(other_site) if other_site else None
    return words


def letter(subject: str, lines: list) -> str:
    """A link that starts a letter to the project's address: its subject and its lines, with a blank line before the
    last, which is the one the reader finishes."""
    body = "\n".join(lines[:-1]) + "\n\n" + lines[-1]
    quote = lambda text: urllib.parse.quote(text, safe="")
    return f"mailto:{CONTACT}?subject={quote(subject)}&body={quote(body)}"


def translated(words: sentences.Words, at: str) -> dict | None:
    """What a page of a translated site carries at its foot, above the credit: the line that says it is a translation
    from English and may have mistakes, and the link that starts a letter to the project's address with the page's own
    address in it. `at` is where the page sits under its site. None for an English page: English is the original, and
    shows none of it."""
    line = sentences.translated(words)
    if line is None:
        return None
    subject, *lines = sentences.translation_mail(words, f"{site_of(words)}/{at}")
    return {"line": line, "report": words.raw("ui.translation.report"), "href": letter(subject, lines), "english": english_page(words, at)}


def english_page(words: sentences.Words, at: str) -> str | None:
    """The same page on the English site, in full, which a translated page's copy as text gives after the line. None
    for an English page. It is the English site's own address whatever the page's language link opens: a copy names
    every page by its own address, as it names itself, and a preview's address is only in a link a reader taps."""
    return None if words.language == "en" else f"{SITES['en']}/{at}"


def edition_label(words: sentences.Words, month: str) -> str:
    """A month as a label that stands alone: in a page's top strip and in the month picker. Spanish writes a month
    small, so a label that opens with one is given its capital here. English is unchanged by it."""
    return sentences.capital(words.raw("ui.site.edition").format(month=words.month(month), year=months.split(month)[0]))


def shared(words: sentences.Words, root: str) -> dict:
    """What every page carries: the footer's links and the credit."""
    ui = words.raw("ui")
    return {
        "lang": words.language, "root": root, "ui": ui,
        "nav": [{"href": root + page, "label": ui["site"][page]} for page in ("questions", "about", "methods", "corrections")],
        "credit": credit(words, root),
    }


def plain_postmark(logo: Path) -> str:
    """The inside of the plain postmark, for the top strip of every page but the front page."""
    inner = re.search(r"<svg[^>]*>(.*)</svg>", (Path(logo) / "postmark-plain.svg").read_text(), re.S).group(1)
    return re.sub(r"<title>.*?</title>", "", inner, flags=re.S).strip()


WIDE_FIGURE = 5     # characters in a per-day figure with more than one decimal, from which the table of 12 months takes three to a row


def receipt_page(words: sentences.Words, zip_code: str, v: rules.Verdict, series: dict, said: dict, areas: dict, month: str, logo: Path, root: str,
                 at: str, title: str, close: str, count: str, records: str, dataset: str, text: str, pulled: str, officers: dict | None = None,
                 table: str | None = None,
                 fold: bool = False, of: str = "reported_crime", kind: str | None = None, by_officers: bool = False, reports: int | None = None,
                 lifeline: str | None = None) -> dict:
    """What the receipt's template is given, for a zip's reported crime, for its calls or for one kind of call in it,
    or for the whole city's reported crime, which has no zip. `said` is the receipt's filled sentences, `at` its
    address on the site, `count` the strings that say a month's count, and `officers` the kinds of call police start,
    which the receipt for calls lists apart. A receipt for one kind has no "What drove it", and its per-day figures
    take the decimals its sentences were filled with.

    The rest is for the receipt's data file (sazips/site/data.py): the day of the pull, what was counted (`of`), the
    city's name for the one kind and whether police mostly start it, and the police reports a zip's offenses came from."""
    ui, places = words.raw("ui"), said.get("places", 1)
    openable(v.last.count + v.this.count)       # the two months its button opens
    named = areas_module.named(areas[zip_code]) if areas.get(zip_code) else []
    linked = [area for area in named if area in SUBSTATIONS]
    look = sentences.look_further(words, zip_code, linked, "receipt")
    address = f"{site_of(words)}/{at}"
    span = [m for m, _ in v.baseline]
    cells = [{"month": words.raw("months.short.names")[months.split(m)[1] - 1], "rate": sentences.rate(Fraction(n, months.days_in(m)), places)} for m, n in v.baseline]
    return {
        **shared(words, root), "side": v.status, "address": address, "title": title,
        "card": card(words, sentences.card_receipt(words, zip_code, v, calls=of == "police_calls", kind=kind).text,
                     f'{said["last"].text} {sentences.ranking(words, city=zip_code is None)}', address),
        "postmark": plain_postmark(logo),
        "other_language": other_language(words, root, at), "translated": translated(words, at),
        "close": close,
        "headline": said["headline"].text, "last": said["last"].text,
        "chart": {"alt": said["chart_alt"].text, "bars": month_bars(series, v, CHART), **usual_band(series, v),
                  "first": words.month_year(span[0], short=True), "last": words.month_year(month, short=True), "caption": said["chart_caption"].text},
        # Four months to a row, or three when a kind's figures have more decimals and run to five characters: at 390 px
        # a quarter of the row holds "156.9" and not "0.000". Below 390 px every table is three to a row (the stylesheet).
        "table": {"label": said["table"].text, "cells": cells, "wide": places > 1 and max(len(cell["rate"]) for cell in cells) >= WIDE_FIGURE},
        "months": [{"month": words.month_year(r.month), "rate": sentences.rate(r.per_day, places),
                    "count": words.raw(f"{count}.one" if r.count == 1 else f"{count}.other").format(count=words.number(r.count))}
                   for r in (v.last, v.this)],
        "why": [line.text for line in (said["why"], said["extreme"], said.get("began"), said["small"]) if line],
        # A long list is whole in the page: the first eight rows show, and a button opens the rest (room: a fold, never a cut).
        "types": {"label": said["types_label"].text,
                  "rows": [{**row, "more": place >= sentences.FOLD} for place, row in enumerate(said["types"])] if fold else said["types"],
                  "show": words.line("brief.kinds.fold.show", count=words.count(len(said["types"]))).text if fold and len(said["types"]) > sentences.FOLD else None,
                  "outside": said["outside"].text if said.get("outside") else None,
                  "said": " ".join(line.text for line in said["drove"]),
                  "listed": said["listed"].text if said["listed"] else None, "officers": officers} if "drove" in said else None,
        "counted": [said["counted"][0].text, " ".join(line.text for line in said["counted"][1:])],
        # Reported crime's button opens the city's own table, and the query the count is checked by is the link under
        # it. Calls have no table that can be set to a month: their button opens the query, and a line says what opens.
        "source": {"credit": said["source"].text, "open": said["open"].text, "records": records, "table": table, "dataset": dataset},
        # What opens is the city's records as they are that day, and the page says so under the button.
        "today": said["today"].text,
        "mind": [line.text for line in said["mind"]],
        "lifeline": lifeline,       # where to call, on a receipt that gives a count of suicide calls (sentences.lifeline)
        "look": {"lead": look["lead"].text, "who": look["who"].text, "ai": look["copy"].text, "lookup": LOOKUP, "dashboard": DASHBOARD,
                 "saffe": [{"href": SUBSTATION + SUBSTATIONS[area], "label": label} for area, label in look["saffe"]]},
        "report": report_address(words, zip_code, month, said["headline"].text, address), "computed": said["computed"].text,
        "text": text, "text_href": f"../{at.rsplit('/', 1)[1]}.txt",
        "data": data_module.receipt(words, zip_code, v, said, {
            "page": address, "text": f"{address}.txt", "license": LICENSE, "offenses_file" if of == "reported_crime" else "calls_file": dataset,
            "corrections": f"{site_of(words)}/{CORRECTIONS}", "records": records}, pulled, of, kind=kind, by_officers=by_officers, reports=reports),
        "data_href": f"../{at.rsplit('/', 1)[1]}.json",
    }


def receipt_context(counts, areas: dict, types: dict, reports: dict, zip_code: str, month: str, pulled: str, words: sentences.Words,
                    logo: Path = LOGO, root: str = "../../../") -> dict:
    """Everything the receipt's template is given, for a zip flagged on reported offenses in `month`."""
    v = rules.judge(counts.by_zip[zip_code], month, counts.first)
    if not v.flagged:
        raise ValueError(f"{zip_code} is not flagged in {month}: only a flagged zip has a receipt")
    series, ui = counts.by_zip[zip_code], words.raw("ui")
    judged_types = [(name, rules.judge(s, month, counts.first)) for (z, name), s in sorted(types.items()) if z == zip_code]
    said = sentences.receipt(words, zip_code, v, series, counts.first, judged_types, reports.get((zip_code, month)), pulled)
    at = receipt_address(zip_code, month)
    return receipt_page(
        words, zip_code, v, series, said, areas, month, logo, root, at,
        title=ui["receipt"]["title"].format(zip=zip_code, month=words.month(month), year=months.split(month)[0]),
        close=root + front_address(month), count="receipt.count", records=records_address(zip_code, v.last.month, month), dataset=DATASET,
        table=table_address(zip_code, v.last.month, month),
        text=sentences.receipt_text(words, zip_code, v, said, f"{site_of(words)}/{at}", english=english_page(words, at)), pulled=pulled,
        reports=reports.get((zip_code, month)))


def city_receipt_context(counts, city_types: dict, month: str, pulled: str, words: sentences.Words,
                         logo: Path = LOGO, root: str = "../../") -> dict:
    """Everything the receipt's template is given, for the whole city's reported crime in a month when the rule flags
    its total. Every flag gets a receipt, and the city's is the first a reader meets: the front page says it once, under
    its headline. `city_types` is the city's offenses by type and month. It closes to the front page, where its link is.

    It does not say how many police reports the month's offenses came from, as a zip's does. The snapshot counts reports
    zip by zip, and a report that lists offenses in two zips is in both counts: added up, November 2024 gives 10,320
    where the city's service, asked for the whole city, gives 10,309."""
    v = rules.judge(counts.city, month, counts.first)
    if not v.flagged:
        raise ValueError(f"the city's total is not flagged in {month}: only a flag has a receipt")
    ui = words.raw("ui")
    judged_types = [(name, rules.judge(series, month, counts.first)) for name, series in sorted(city_types.items())]
    said = sentences.receipt_city(words, v, counts.city, counts.first, judged_types, pulled)
    at = city_receipt_address(month)
    return receipt_page(
        words, None, v, counts.city, said, {}, month, logo, root, at,
        title=ui["receipt"]["title_city"].format(month=words.month(month), year=months.split(month)[0]),
        close=root + front_address(month), count="receipt.count", records=city_records_address(v.last.month, month), dataset=DATASET,
        table=table_address(None, v.last.month, month),
        text=sentences.receipt_text(words, None, v, said, f"{site_of(words)}/{at}", english=english_page(words, at)), pulled=pulled)


def calls_receipt_context(b: brief_module.Brief, tables: brief_module.Tables, areas: dict, pulled: str, words: sentences.Words,
                          logo: Path = LOGO, root: str = "../../../") -> dict:
    """Everything the receipt's template is given, for a zip whose calls the rule flags in the brief's month. It is the
    receipt's page, and its strip closes to the brief, where its link is. The kinds of call are the brief's own judging
    of them, so the receipt and the brief's list cannot disagree."""
    zip_code, month, v = b.zip_code, b.month, b.calls
    if not v.flagged:
        raise ValueError(f"{zip_code}'s calls are not flagged in {month}: only a flag has a receipt")
    series, ui = tables.calls.by_zip[zip_code], words.raw("ui")
    said = sentences.receipt_calls(words, zip_code, v, series, tables.calls.first, b.kinds, pulled)
    at = calls_receipt_address(zip_code, month)
    officers = {"heading": ui["brief"]["kinds"]["officers"], "rows": said["officers"], "note": ui["brief"]["kinds"]["officers_note"]} if said["officers"] else None
    crisis = sentences.lifeline(words, [kind.name for kind in list(b.kinds.judged) + list(b.kinds.officers)])     # the kinds this receipt lists
    return receipt_page(
        words, zip_code, v, series, said, areas, month, logo, root, at,
        title=ui["receipt"]["title_calls"].format(zip=zip_code, month=words.month(month), year=months.split(month)[0]),
        close=root + brief_address(zip_code, month), count="receipt.calls.count", records=calls_records_address(zip_code, v.last.month, month),
        dataset=CALLS_DATASET, text=sentences.receipt_text(words, zip_code, v, said, f"{site_of(words)}/{at}", calls=True, english=english_page(words, at), lifeline=crisis), pulled=pulled, officers=officers, fold=True,
        of="police_calls", lifeline=crisis)


def flagged_kinds(b: brief_module.Brief) -> list:
    """The kinds of call a brief calls unusually high or low, each of which has a receipt: (kind, whether police mostly start it)."""
    return [(kind, False) for kind in b.kinds.outside if kind.verdict.flagged] + [(kind, True) for kind in b.kinds.officers if kind.verdict.flagged]


def kind_receipt_context(b: brief_module.Brief, kind, by_officers: bool, tables: brief_module.Tables, areas: dict, pulled: str, words: sentences.Words,
                         logo: Path = LOGO, root: str = "../../../../") -> dict:
    """Everything the receipt's template is given, for one kind of call the rule flags in the brief's zip and month.
    `kind` is the brief's own judging of it (`kinds.Kind`), so the receipt and the brief's row cannot disagree. Like the
    receipt for the zip's calls it closes to the brief, where its link is. It sits one folder deeper."""
    zip_code, month, v = b.zip_code, b.month, kind.verdict
    if not v.flagged:
        raise ValueError(f"{kind.name} calls in {zip_code} are not flagged in {month}: only a flag has a receipt")
    series, ui, named = tables.kinds[zip_code, kind.name], words.raw("ui"), words.call(kind.name)
    said = sentences.receipt_kind(words, zip_code, kind.name, v, series, tables.calls.first, by_officers, pulled)
    at = kind_receipt_address(zip_code, month, kind.name)
    crisis = sentences.lifeline(words, [kind.name])
    return receipt_page(
        words, zip_code, v, series, said, areas, month, logo, root, at,
        title=ui["receipt"]["title_kind"].format(zip=zip_code, month=words.month(month), year=months.split(month)[0], kind=named["label"]),
        close=root + brief_address(zip_code, month), count="receipt.calls.count",
        records=kind_records_address(zip_code, kind.name, v.last.month, month), dataset=CALLS_DATASET,
        text=sentences.receipt_text(words, zip_code, v, said, f"{site_of(words)}/{at}", kind=named["label"], english=english_page(words, at), lifeline=crisis), pulled=pulled,
        of="kind_of_call", kind=kind.name, by_officers=by_officers, lifeline=crisis)


MAP_ORDER = ("focus", "city", "road", "zip")   # the order a brief's map names things in, for someone hearing the page
MAP_LOOK = {"focus": "here", "city": "town", "road": "highway", "zip": "neighbor"}   # the stylesheet's class for each kind of name


def locator_context(locator: maps.Locator, covered: coverage_module.Coverage, month: str, words: sentences.Words, root: str, briefed,
                    src: str | None = None) -> dict:
    """A brief's map: the picture, the words that stand in for it, and each name with its place.

    A bordering zip is a link when the site has a brief for it, and plain text when it does not. `src` is where the
    picture is, when it is not at the zip's own address on the site.
    """
    zip_code, label = locator.zip_code, words.raw("ui.brief.map.neighbor")
    names = sorted(locator.names, key=lambda name: (MAP_ORDER.index(name.kind), name.text))
    linked = {name.text for name in names if name.kind == "zip" and name.text in briefed}
    taps = locator.taps(linked)
    alt = sentences.locator_alt(words, zip_code, covered, sorted(name.text for name in locator.named("road")))
    return {
        "src": src or root + locator_address(zip_code), "width": locator.width, "height": locator.height,
        "alt": " ".join(line.text for line in alt),
        "caption": sentences.locator_caption(words, zip_code, covered).text,
        "names": [{"look": MAP_LOOK[name.kind], "text": name.text, "x": f"{name.x:g}", "y": f"{name.y:g}", "chip": name.chip,
                   "href": root + brief_address(name.text, month) if name.text in linked else None,
                   "tap": [f"{side:g}" if side is not None else None for side in taps[name.text]] if name.text in linked else None,
                   "label": label.format(zip=name.text) if name.kind == "zip" else None} for name in names],
    }


def render_locator(shown: dict) -> str:
    """One map as the brief draws it: the figure alone, for a sheet of maps to look over."""
    return environment().get_template("locator.html").render(map=shown)


def against_last_year(words: sentences.Words, here: rules.Verdict, city: rules.Verdict) -> dict:
    """A section's second figure on a brief: how the month moved against the same month last year, over the city's move.

    From under 30 that month a percent would mislead, so the figure is that month's count, and says why there is no
    percent. The city's move is left out with it: a zip is set beside the city only by how much each changed.
    """
    figures, name = words.raw("ui.brief.calls"), words.month(here.this.month)
    if not brief_module.in_percent(here.year_ago):
        return {"label": figures["last"].format(month=name), "value": words.number(here.year_ago), "note": figures["few_then"]}
    how, beside = sentences.moved(here.this.count, here.year_ago), sentences.moved(city.this.count, city.year_ago)
    return {"label": figures["against"].format(month=name), "value": figures[how[0]].format(percent=how[1]),
            "note": figures["city_" + beside[0]].format(percent=beside[1]) if beside else ""}


def brief_context(b: brief_module.Brief, tables: brief_module.Tables, areas: dict, pulled: str, words: sentences.Words,
                  logo: Path = LOGO, root: str = "../../", locator: maps.Locator | None = None, briefed=None) -> dict:
    """Everything the brief's template is given.

    `locator` is the zip's map, read from the site's own folder when none is given. `briefed` names the zips the
    site has a brief for, which decides which of the map's bordering zips are links: every zip the wait table holds
    when none are given.
    """
    locator = locator or maps.load_locator(b.zip_code)
    briefed = {key[0] for key in tables.waits.cells} if briefed is None else set(briefed)
    ui, zip_code, month = words.raw("ui"), b.zip_code, b.month
    page, name, year = ui["brief"], words.month(month), months.split(month)[0]
    # Each chart of months starts two years back, or at the first month on file: what is said of it starts there too.
    back = months.shift(month, -BRIEF_MONTHS)
    said = sentences.brief_page(words, b, crime_from=max(tables.offenses.first, back), calls_from=max(tables.calls.first, back))
    address = f"{site_of(words)}/{brief_address(zip_code, month)}"
    last_day = f"{month}-{months.days_in(month):02d}"
    v, wait, emergency = b.calls, b.waited.non_emergency, b.waited.emergency

    against = lambda here, city: against_last_year(words, here, city)

    # The opening: five sentences, or for a zip whose crime is too few to judge, a headline and two paragraphs.
    lead = [line.text for line in said["lead"]]
    if b.small:
        turn = next(i for i, line in enumerate(said["lead"]) if line.key == "small.calls.only")
        opening = {"headline": lead[0], "paragraphs": [" ".join(lead[1:turn]), " ".join(lead[turn:])]}
    else:
        opening = {"sentences": lead}

    # Reported crime: the month's totals, the chart, every type of offense over 12 months, and the year so far.
    crime_chart = long_chart(tables.offenses.by_zip[zip_code], b.crime, tables.offenses.first)
    count_cell = lambda label, verdict: {"label": label.format(month=name), "value": words.number(verdict.this.count),
                                         "note": sentences.usual_said(words, verdict.this)}
    if b.small:   # a percent of a count this small would mislead, as the opening says: a typical month is given in its place
        second = {"label": page["crime"]["typical"], "value": words.number(int(b.crime.average_count + Fraction(1, 2))), "note": page["crime"]["average"]}
    else:
        second = against(b.crime, b.city_crime)
    most = max((kind.now for kind in b.types), default=0) or 1
    year_key = "years_january" if months.split(month)[1] == 1 else "years"
    # A flag opens its receipt, "How we know", as a flagged zip's row on the front page does. Only a flag has a receipt:
    # the owner's choice of December 2, 2026. For any other reading the brief is its own: the chart, the rule and the records.
    receipts = {**({"crime": receipt_address(zip_code, month)} if b.crime.flagged else {}),
                **({"calls": calls_receipt_address(zip_code, month)} if b.calls.flagged else {})}
    kind_receipts = {kind.name: kind_receipt_address(zip_code, month, kind.name) for kind, _ in flagged_kinds(b)}
    how = lambda measure: {"href": root + receipts[measure], "label": ui["front"]["how_we_know"]} if measure in receipts else None
    crime = {
        "status": {"side": b.crime.status, "label": page["status"][b.crime.status], "how": how("crime")},
        "cells": [count_cell(page["crime"]["count"], b.crime), second],
        "chart": {"alt": said["reported_alt"].text, "bars": crime_chart["bars"], "band_bottom": crime_chart["band_bottom"],
                  "band_height": crime_chart["band_height"], "axis": [words.month_year(m, short=True) for m in crime_chart["months"]],
                  "side": crime_chart["side"]},
        "caption": said["reported_caption"].text,
        "note": " ".join(line.text for line in said["reported_note"]) or None,
        "types": [{"name": words.offense(kind.name)["label"], "count": words.number(kind.now), "change": sentences.type_change(words, kind) or "",
                   "width": int(Fraction(kind.now * 100, most) + Fraction(1, 2)), "more": place >= sentences.FOLD} for place, kind in enumerate(b.types)],
        "types_intro": page["crime"]["types_intro" if b.types_compared else "types_intro_alone"],
        "types_show": said["types"]["show"].text if said["types"]["show"] else None,
        "types_note": said["types"]["note"].text if said["types"]["note"] else None,
        "split": " ".join(line.text for line in said["split"]) or None,
        "years_heading": page["crime"][year_key].format(month=name),
        "years": [{"year": year, "count": words.number(count)} for year, count in b.by_year],
        "years_said": " ".join(line.text for line in said["years"]) or None,
        # The button opens the city's own table of the month's records, and the link under it the query behind the count.
        "records": {"label": said["records"].text, "href": table_address(zip_code, month, month),
                    "raw": records_address(zip_code, month, month)} if said["records"] else None,
    }

    # Calls by month, laid out like "Reported crime": the month's totals, then the chart, then every kind of call.
    chart = long_chart(tables.calls.by_zip[zip_code], v, tables.calls.first)
    calls = {"heading": page["calls"]["heading"], "status": {"side": v.status, "label": page["status"][v.status], "how": how("calls")}, "intro": page["calls"]["intro"],
             "cells": [count_cell(page["calls"]["count"], v), against(v, b.city_calls)],
             "chart": {"alt": said["chart_alt"].text, "bars": chart["bars"], "band_bottom": chart["band_bottom"], "band_height": chart["band_height"],
                       "axis": [words.month_year(m, short=True) for m in chart["months"]], "side": chart["side"]},
             "caption": said["pair"].text if said["pair"] else None}

    # Every kind of call, in up to four parts. A part shows its first eight rows and opens the rest in place.
    def kind_row(listed, place: int) -> dict:
        r, out = listed.verdict.this, listed.verdict.status in sentences.OUTSIDE
        return {"name": words.call(listed.name)["label"], "count": words.number(r.count),
                "usual": sentences.usual_said(words, r),
                "status": page["status"][listed.verdict.status] if out else None, "side": listed.verdict.status if out else None,
                "how": {"href": root + kind_receipts[listed.name], "label": ui["front"]["how_we_know"]} if listed.name in kind_receipts else None,
                "more": place >= sentences.FOLD}

    parts = []
    for key, listed, note in (("outside", b.kinds.outside, None), ("inside", b.kinds.inside, None),
                              ("officers", b.kinds.officers, page["kinds"]["officers_note"]), ("few", b.kinds.few, page["kinds"]["few_note"])):
        if listed:
            parts.append({"key": key, "heading": page["kinds"][key], "ring": key == "few", "note": note,
                          "rows": [kind_row(kind, place) for place, kind in enumerate(listed)],
                          "show": words.line("brief.kinds.fold.show", count=words.count(len(listed))).text if len(listed) > sentences.FOLD else None})
    calls["parts"] = parts
    # Under them, on a brief that lists a kind of suicide call: where to call. One fixed line, and nothing about the count.
    calls["lifeline"] = sentences.lifeline(words, [kind.name for part in (b.kinds.outside, b.kinds.inside, b.kinds.officers, b.kinds.few) for kind in part])
    # Under the list of kinds, as under "Reported crime": the month's calls at the city, behind every count in the section.
    calls["records"] = {"label": said["calls_records"].text, "href": calls_records_address(zip_code, month, month)} if said["calls_records"] else None

    # Waits over the last 12 months.
    def typical(reading) -> str:
        return page["waits"]["few"] if reading.median is None else page["waits"]["minutes"].format(minutes=sentences.minutes(reading.median))

    def timed(reading) -> str:
        return page["waits"]["call"] if reading.timed == 1 else page["waits"]["calls"].format(count=words.number(reading.timed))

    bars = hour_bars(b.waited.by_hour)
    hours = sentences.hours(words, b.waited.by_hour, MARK)
    plain = sentences.hours(words, b.waited.by_hour)
    waited = {
        # A wait from too few timed calls is said in words, not as a figure: the page sets words to fit their half of the row.
        "cells": [{"label": page["waits"]["non_emergency"], "value": typical(wait), "note": timed(wait), "words": wait.median is None},
                  {"label": page["waits"]["emergency"], "value": typical(emergency), "note": timed(emergency), "words": emergency.median is None}],
        "within": None if wait.median is None else [
            {"label": page["waits"][key], "value": page["waits"]["minutes"].format(minutes=sentences.minutes(seconds))}
            for key, seconds in (("half", wait.median), ("three", wait.three_in_four), ("nine", wait.nine_in_ten))],
        "over": said["over"].text if said["over"] else None,
        "hours": {"alt": " ".join([page["waits"]["hours_alt"]] + [line.text for line in plain]), "bars": bars,
                  "axis": [words.hour(hour) for hour in AXIS_HOURS],
                  "key": page["waits"]["no_bar"].format(line=waits.ENOUGH_IN_AN_HOUR) if bars and any(not bar["height"] for bar in bars) else None,
                  "said": bold(hours[0].text), "notes": [line.text for line in hours[1:]]},
    }

    # How calls ended, by kind. The same fold: the first eight rows, then the rest, the kinds officers start, and the smaller kinds together.
    listing = b.listing

    def ended_row(label: str, ending, place: int) -> dict:
        return {"name": label, "calls": page["ended"]["calls"].format(count=words.number(ending.calls)), "percent": ending.percent("report"),
                "parts": [{"how": how, "share": ending.percent(how)} for how in ("report", "no_report", "cancelled") if ending.percent(how)],
                "more": place >= sentences.FOLD}

    folds = listing.listed > sentences.FOLD
    people = [ended_row(words.call(kind.name)["label"], kind.ending, place) for place, kind in enumerate(listing.people)]
    officers = [ended_row(words.call(kind.name)["label"], kind.ending, len(people) + place) for place, kind in enumerate(listing.officers)]
    smaller = ended_row(sentences.smaller_label(words, listing), listing.smaller, sentences.FOLD if folds else 0) if listing.smaller_kinds else None
    ended = {"rows": people, "officers": officers, "officers_more": bool(officers) and officers[0]["more"], "smaller": smaller,
             "show": said["ended_notes"]["show"].text if said["ended_notes"]["show"] else None,
             "said": said["ended"].text, "note": said["ended_notes"]["smaller"].text}

    # Beside the city: how much each changed, and one typical wait.
    here = page["city"]
    beside = lambda now, before: sentences.beside_city(here, now, before)
    city = {"rows": [
        {"label": here["month"].format(month=name), "here": beside(v.this.count, v.year_ago), "city": beside(b.city_calls.this.count, b.city_calls.year_ago)},
        {"label": here["year"], "here": beside(*b.calls_year), "city": beside(*b.city_calls_year)},
        {"label": here["wait"], "here": here["few"] if wait.median is None else sentences.clock(wait.median),
         "city": here["few"] if b.city_wait.median is None else sentences.clock(b.city_wait.median)}],
        "said": said["city"].text}

    named = areas_module.named(areas[zip_code]) if areas.get(zip_code) else []
    look = sentences.look_further(words, zip_code, [area for area in named if area in SUBSTATIONS], "brief")
    # Each receipt's address in full, for the two copies beside the page: by measure, and by the city's name for a kind.
    whole = {measure: f"{site_of(words)}/{at}" for measure, at in receipts.items()}
    whole_kinds = {kind_name: f"{site_of(words)}/{at}" for kind_name, at in kind_receipts.items()}
    return {
        **shared(words, root), "address": address, "zip": zip_code, "small": b.small,
        # A shared link's card: the zip's reported crime in one line, then its calls as the copy as text gives them.
        "card": card(words, sentences.card_brief(words, zip_code, b.crime).text, f"{sentences.calls_line(words, b.calls)} {sentences.ranking(words)}", address),
        "title": page["title"].format(zip=zip_code, month=name, year=year), "description": " ".join(lead[:2]),
        "postmark": plain_postmark(logo), "home": root + front_address(month),
        "edition": edition_label(words, month),
        "other_language": other_language(words, root, brief_address(zip_code, month)), "translated": translated(words, brief_address(zip_code, month)),
        "lead": page["lead"].format(day=words.day(last_day)), "opening": opening,
        "map": locator_context(locator, b.coverage, month, words, root, briefed),
        "crime": crime, "calls": calls, "waits": waited, "ended": ended, "city": city,
        "look": {"lead": look["lead"].text, "who": look["who"].text, "ai": look["copy"].text, "lookup": LOOKUP, "dashboard": DASHBOARD,
                 "saffe": [{"href": SUBSTATION + SUBSTATIONS[area], "label": label} for area, label in look["saffe"]]},
        # The key to the marks a reading carries. A reader met the ring first, with nothing to say what it was.
        "marks": [{"swatch": "high", "label": page["status"]["high"]}, {"swatch": "low", "label": page["status"]["low"]},
                  {"swatch": "ink", "label": page["marks"]["other"]}, {"swatch": "ring", "label": page["status"]["few"]}],
        "read": [" ".join(line.text for line in group) for group in said["read"]], "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
        "today": sentences.today(words, pulled).text,       # under each of the two buttons that open the city's records
        "text": sentences.brief_text(words, b, said, address, last_day, pulled, {**whole, "kinds": whole_kinds},
                                     english=english_page(words, brief_address(zip_code, month))),
        "text_href": f"../{month}.txt",
        # The data file beside the page: the same figures as numbers, for a program (sazips/site/data.py).
        "data": data_module.brief(words, b, tables, said, {
            "page": address, "text": f"{address}.txt", "license": LICENSE, "offenses_file": DATASET, "calls_file": CALLS_DATASET,
            "corrections": f"{site_of(words)}/{CORRECTIONS}", "receipts": {**whole, "kinds": whole_kinds},
            "records": {"crime": crime["records"]["raw"] if crime["records"] else None, "calls": calls["records"]["href"] if calls["records"] else None},
        }, last_day, pulled, words.area(named) if named else None, crime_from=max(tables.offenses.first, back), calls_from=max(tables.calls.first, back)),
        "data_href": f"../{month}.json",
    }


def render_brief(context: dict) -> str:
    return environment().get_template("brief.html").render(**context)


def load_tables(offenses, calls, types, groups, kinds, waits_path, outcomes_path, starts_path, city_types=None, city_waits=None,
                locators=coverage_module.MEASURED) -> brief_module.Tables:
    """The tables a brief is read from, each from its file. How much of each zip San Antonio covers is read from beside its map."""
    return brief_module.Tables(
        offenses=counts_module.load(offenses), calls=counts_module.load(calls),
        types=counts_module.load_types(types, "offenses"), groups=counts_module.load_groups(groups),
        kinds=counts_module.load_types(kinds, "calls"), waits=waits.load(waits_path),
        outcomes=outcomes.load(outcomes_path), starts=starts.load(starts_path),
        city_types=counts_module.load_city_types(city_types) if city_types else None,
        city_waits=waits.load_city(city_waits) if city_waits else None,
        coverage=coverage_module.load(locators))


def render_receipt(context: dict) -> str:
    return environment().get_template("receipt.html").render(**context)


# ------------------------------------------------------------------- methods

def example_bar(example) -> dict:
    """Where an example's parts sit along its bar, in percent of its width. `example` is a methods.Example.

    The band, the flag line and the two marks sit where the figures put them. A label gives way so that it stays on the
    bar and clear of its neighbour, on a bar as narrow as a 320 px screen leaves: every month from February 2024 to
    October 2026 was drawn at 320, 360 and 390 px to set these, and October 2026 sits where it did without them.
    """
    v = example.verdict
    low, high = methods_module.axis(example)
    at = lambda value: round((float(value) - low) / (high - low) * 100, 1)
    within = lambda value, least, most: min(max(value, least), most)
    left, right = at(v.low_per_day), at(v.high_per_day)
    last, this = at(example.per_day(v.last)), at(example.per_day(v.this))
    line = at(example.line_per_day)
    # The flag line's label sits at the end of the bar the line is nearer: the left for a low side, the right for a high one.
    line_end = "start" if line < (left + right) / 2 else "end"
    # The usual range's label is centred over its band, but no nearer the flag line's label than its own width allows,
    # and no further than keeps it on the bar.
    places = min(example.places, 2)
    nearest, furthest = USUAL_ROOM[places]
    usual = within(round((left + right) / 2, 1), *((nearest, furthest) if line_end == "start" else (100 - furthest, 100 - nearest)))
    # A month's label is centred under its mark, but no nearer an end of the bar than half its own width.
    room = UNDER_ROOM[places]
    last_under, this_under = within(last, room, 100 - room), within(this, room, 100 - room)
    return {"band_left": f"{left:.1f}", "band_width": f"{round(right - left, 1):.1f}", "usual_at": f"{usual:.1f}", "line_at": f"{line:.1f}", "line_end": line_end,
            "last_at": f"{last:.1f}", "this_at": f"{this:.1f}", "last_under": f"{last_under:.1f}", "this_under": f"{this_under:.1f}",
            # Two months whose labels would sit close together share one label, set at the nearer end of the bar.
            "together": abs(this_under - last_under) < TOGETHER, "end": "left" if (this + last) / 2 < 50 else "right"}


def methods_context(tables: brief_module.Tables, month: str, pulled: str, words: sentences.Words, logo: Path = LOGO, root: str = "../",
                    briefed=None) -> dict:
    """What the methods page shows. Its figures and its worked examples come from the tables for `month`, the newest
    edition. A month has two examples, one or none: the page shows the ones there are.

    `briefed` names every zip the site has a brief for. An example opens its zip's brief only when the site has it, as a
    bordering zip on a brief's map does; left out, every zip is taken to have one."""
    ui = words.raw("ui")
    page = ui["methods"]
    f = methods_module.facts(tables, month)
    said = sentences.methods(words, f)
    text = lambda key: said[key].text
    last_day = f"{month}-{months.days_in(month):02d}"

    def example(shown, link: dict) -> dict:
        v = shown.verdict
        return {"zip": shown.zip_code, "status": {"side": v.status if v.flagged else "", "label": ui["brief"]["status"][v.status]},
                "mark": v.status if v.flagged else "", "bar": example_bar(shown), "link": link,
                **{key: line.text for key, line in sentences.methods_example(words, shown).items()}}

    def entry(table: dict, **more) -> dict:
        return {"term": table["term"], "text": table["text"], **more}

    # Each table of names is in the order of the site's own words, so a reader can look one up. It folds after eight rows.
    names = lambda table: [{"says": table[city]["label"], "city": city, "more": place >= sentences.FOLD}
                           for place, city in enumerate(sorted(table, key=lambda city: (table[city]["label"].lower(), city)))]
    offense_names, call_names = words.raw("names.offenses"), words.calls()        # only the names in use: sentences.UNCONFIRMED
    judged = page["judged"]
    return {
        "lang": words.language, "title": page["title"], "root": root, "home": root, "ui": ui, "page": page, "postmark": plain_postmark(logo),
        "other_language": other_language(words, root, "methods"), "translated": translated(words, "methods"),
        "contents": [{"href": f"#{key}", "label": label} for key, label in page["contents"].items()],
        "data": {"entries": [{"term": page["data"]["offenses"], "text": text("offenses")}, {"term": page["data"]["calls"], "text": text("calls")}],
                 "links": [{"href": DATASET, "label": page["data"]["offenses_link"]}, {"href": CALLS_DATASET, "label": page["data"]["calls_link"]}]},
        "counted": [entry(page["counted"]["month"]), entry(page["counted"]["offenses"]), entry(page["counted"]["calls"]),
                    entry(page["counted"]["reporting"]), {"term": page["counted"]["zip"], "text": text("zip")}, entry(page["counted"]["areas"])],
        "judged": {"range": entry(judged["range"]), "inside": entry(judged["inside"]), "outside": text("outside"), "few": text("few"),
                   # A flagged zip's example opens its receipt. The other opens its brief: a zip that is not flagged has no receipt.
                   "examples_heading": text("examples") if f.examples else None,
                   "examples": [example(shown, {"href": f"{root}{receipt_address(shown.zip_code, month)}", "label": judged["receipt"]} if shown is f.flagged
                                        else {"href": f"{root}{brief_address(shown.zip_code, month)}", "label": judged["brief"]}
                                        if briefed is None or shown.zip_code in set(briefed) else None) for shown in f.examples],
                   "fine": [{"term": judged["why"]["term"], "text": text("why")}, entry(judged["deviation"]), entry(judged["city"]),
                            {"term": judged["percent"]["term"], "text": text("percent")},
                            {"term": judged["front"]["term"], "text": text("front")}, {"term": judged["dates"]["term"], "text": text("dates")}]},
        "waits": [entry(page["waits"]["typical"]), entry(page["waits"]["emergency"]), {"term": page["waits"]["left"], "text": text("left")}],
        "outcomes": {"rows": [{"says": page["outcomes"]["endings"][key], "city": page["outcomes"]["city"][key]} for key in ("report", "none", "cancelled")],
                     "said": text("rows")},
        "notcovered": {"entries": [{"term": page["notcovered"]["cities"], "text": text("cities"), "listed": text("names")},
                                   entry(page["notcovered"]["outside"]), entry(page["notcovered"]["other"])], "zips": text("zips")},
        "limits": [entry(page["limits"][key]) for key in ("reported", "fbi", "change", "places")],
        "names": {"offenses": names(offense_names), "offenses_show": words.line("brief.types.show", count=words.count(len(offense_names))).text,
                  "calls": names(call_names),
                  "calls_show": words.line("brief.kinds.fold.show", count=words.count(len(call_names))).text},
        # A month with no flagged zip has no receipt for a zip. Its receipt is the list of every zip, as on its front page.
        "check": [{"href": f"{root}{receipt_address(f.flagged.zip_code, month)}", "label": page["check"]["receipt"]} if f.flagged
                  else all_zips_link(words, f.judged, month, root),
                  *([{"href": CODE, "label": page["check"]["code"]}] if CODE else []), {"href": f"{root}corrections", "label": page["check"]["corrections"]}],
        "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
        "nav": [{"href": root + name, "label": ui["site"][name]} for name in ("questions", "about", "methods", "corrections")],
        "credit": credit(words, root),
        "text_href": f"{root}{METHODS}.txt",
        "cite": sentences.cite(words, "methods", f"{site_of(words)}/{METHODS}", month),       # the page is written with the newest edition
        "card": card(words, page["title"], f'{page["headline"]} {page["lead"]}', f"{site_of(words)}/{METHODS}"),
    }


def render_methods(context: dict) -> str:
    return environment().get_template("methods.html").render(**context)


def index_context(words: sentences.Words, methods: dict, month: str, editions: list) -> dict:
    """What the index for agents holds beside the methods page's own entries: the lines to read the site's figures by,
    each kind of page's address, and each link's title and address. `editions` is every edition the site has, and
    `month` the newest of them.

    An address is written by the function that writes it for the site, with {month}, {zip} and {kind} standing for
    its parts, so the index cannot fall behind the site. A link opens a page's copy as text and is named by that
    copy's own title."""
    ui = words.raw("ui")
    t, title = ui["index"], ui["copy"]["title"]
    said = lambda m: ui["site"]["edition"].format(month=words.month(m), year=months.split(m)[0])
    m, z, kind = "{month}", "{zip}", "{kind}"
    patterns = {"front": front_address(m).rstrip("/"), "zips": all_zips_address(m), "brief": brief_address(z, m),
                "receipt": receipt_address(z, m), "calls": calls_receipt_address(z, m), "kind": f"{calls_receipt_address(z, m)}/{kind}",
                "city": city_receipt_address(m)}
    copy = lambda at: f"{site_of(words)}/{at}.txt"
    front = lambda edition: {"title": title["front"].format(month=said(edition)), "address": copy(front_address(edition).rstrip("/"))}
    return {
        "source": ui["questions"]["foot"]["source"],
        "translated": sentences.copy_translated(words, f"{SITES['en']}/{INDEX}"),      # on a translated site: the line, then the English index
        # What goes with a figure wherever it is taken: the front page's lines, what a call is, that nothing here
        # ranks zips, and how many zips San Antonio police cover only in part.
        "read": [*ui["front"]["read_lines"], ui["brief"]["read"]["call"], words.raw("receipt.text.ranking"), methods["notcovered"]["zips"]],
        "where": [t["copies"], t["parts"].format(month=m, zip=z, kind=kind, example=month, said=said(month)),
                  t["span"].format(first=said(editions[0]), newest=said(editions[-1])), t["receipts"], t["briefs"]],
        "patterns": [{"address": f"{site_of(words)}/{address}", "what": t["page"][name]} for name, address in patterns.items()],
        "newest": [front(month), {"title": title["zips"].format(month=said(month)), "address": copy(all_zips_address(month))}],
        "site": [{"title": title[name], "address": copy(name)} for name in (METHODS, QUESTIONS, ABOUT, CORRECTIONS)],
        "months": [front(edition) for edition in reversed(editions)],
    }


def build_methods(tables: brief_module.Tables, month: str, pulled: str, out, language: str = "en", logo: Path = LOGO, briefed=None,
                  editions=None, other_site: str | None = None) -> list:
    """Write the methods page under `out`, from the tables for the newest edition, and the index for agents, which
    says what a reading means in the methods page's own entries. Returns the files written. Both are the site's, not
    a month's: write them only when the newest edition is built.

    `editions` names every edition the site has, for the index's list of months. Without it the list is the months the
    tables can judge, as the front page's month picker is."""
    path, text, index = Path(out) / METHODS / "index.html", Path(out) / f"{METHODS}.txt", Path(out) / INDEX
    path.parent.mkdir(parents=True, exist_ok=True)
    words = site_words(language, other_site)
    context = methods_context(tables, month, pulled, words, logo, briefed=briefed)
    path.write_text(render_methods(context), encoding="utf-8")
    text.write_text(copies.methods(context, site_of(words), METHODS), encoding="utf-8")       # and its copy as plain text beside it
    editions = sorted(editions) if editions else months.span(edition.first_judgeable(tables.offenses), month)
    if editions[-1] != month:
        raise ValueError(f"the index for agents is written with the newest edition, and the editions named run to {editions[-1]}, not {month}")
    index.write_text(copies.index(context, site_of(words), index_context(words, context, month, editions)), encoding="utf-8")
    return [path, text, index]


def questions_context(tables: brief_module.Tables, month: str, pulled: str, words: sentences.Words, briefed, logo: Path = LOGO, root: str = "../") -> dict:
    """What the questions page shows. Its answers are fixed words but for a figure and two example links, which come
    from the tables for `month`, the newest edition. `briefed` names every zip the site has a brief for."""
    ui = words.raw("ui")
    page = ui["questions"]
    f = questions_module.facts(tables, month, briefed, maps.load_shapes()["zips"])     # the site's own maps, as the front page's zip box goes by
    said = sentences.questions(words, f)
    last_day = f"{month}-{months.days_in(month):02d}"
    opens = {"official": root + "about", "source": OPEN_DATA, "updated": root + "corrections", "range": root + "methods",
             "few": root + brief_address(f.few, month) if f.few else None, "ranking": root + "methods",
             "check": root + receipt_address(f.receipt, month) if f.receipt else None, "more": DASHBOARD}

    def asked(key: str) -> dict:
        fixed = page[key]
        label = said[f"{key}_link"].text if f"{key}_link" in said else fixed.get("link")
        link = {"href": opens[key], "label": label} if label and opens[key] else None
        if key == "check" and link is None:     # a month with no flagged zip: its receipt is the list of every zip, as on its front page
            link = all_zips_link(words, f.judged, month, root)
        return {"question": fixed["question"], "answer": said[key].text if key in said else fixed["answer"], "link": link}

    return {
        "lang": words.language, "title": page["title"], "root": root, "home": root, "ui": ui, "page": page, "postmark": plain_postmark(logo),
        "other_language": other_language(words, root, "questions"), "translated": translated(words, "questions"),
        "asked": [asked(key) for key in sentences.QUESTIONS],
        "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
        "nav": [{"href": root + name, "label": ui["site"][name]} for name in ("questions", "about", "methods", "corrections")],
        "credit": credit(words, root),
        "text_href": f"{root}{QUESTIONS}.txt",
        "cite": sentences.cite(words, "questions", f"{site_of(words)}/{QUESTIONS}", month),       # the page is written with the newest edition
        "card": card(words, page["title"], f'{page["headline"]} {page["lead"]}', f"{site_of(words)}/{QUESTIONS}"),
    }


def render_questions(context: dict) -> str:
    return environment().get_template("questions.html").render(**context)


def build_questions(tables: brief_module.Tables, month: str, pulled: str, out, briefed, language: str = "en", logo: Path = LOGO,
                    other_site: str | None = None) -> list:
    """Write the questions page under `out`, from the tables for the newest edition. Returns the files written.
    Like the methods page it is the site's, not a month's: write it only when the newest edition is built."""
    path, text = Path(out) / QUESTIONS / "index.html", Path(out) / f"{QUESTIONS}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    words = site_words(language, other_site)
    context = questions_context(tables, month, pulled, words, briefed, logo)
    path.write_text(render_questions(context), encoding="utf-8")
    text.write_text(copies.questions(context, site_of(words), QUESTIONS), encoding="utf-8")   # and its copy as plain text beside it
    return [path, text]


def report_address(words: sentences.Words, zip_code: str, month: str, claim: str, address: str) -> str:
    """Where a receipt's "Report a problem" link goes: a letter to the project's address, with the zip, the month, what
    the receipt says and the page already in it."""
    subject, *lines = [line.text for line in sentences.report_mail(words, zip_code, month, claim, address)]
    return letter(subject, lines)


def about_context(month: str, pulled: str, words: sentences.Words, logo: Path = LOGO, root: str = "../") -> dict:
    """What the About page shows: fixed words, the maker's name, the project's address as a link for mail, and the
    footer every page carries, dated by `month`, the newest edition. The maker's name is plain words here: every other
    page's credit opens this page for it. The link to the code is there once the code can be read."""
    ui = words.raw("ui")
    page = ui["about"]
    last_day = f"{month}-{months.days_in(month):02d}"
    link = lambda href, label: Markup('<a href="{}">{}</a>').format(href, label)
    return {
        **shared(words, root), "title": page["title"], "home": root, "page": page, "postmark": plain_postmark(logo),
        "other_language": other_language(words, root, "about"), "translated": translated(words, "about"),
        "made": Markup(escape(page["who"]["made"])).format(maker=ui["site"]["maker"]),
        "credit": credit(words, root, linked=False),
        "what": [*[page["what"][key] for key in ("independent", "noncommercial", "ranking", "open")],
                 *([] if words.language == "en" else [ui["translation"]["about"]])],     # and, on a translated site, how the translation was made
        "links": [{"href": root + "methods", "label": page["what"]["methods"]}, *([{"href": CODE, "label": page["what"]["code"]}] if CODE else [])],
        "write": Markup(escape(page["touch"]["write"])).format(address=link("mailto:" + CONTACT, CONTACT)),
        "wrong": [page["wrong"][key] for key in ("math", "city")],
        "corrections": root + "corrections",
        "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
        "text_href": f"{root}{ABOUT}.txt",
        "cite": sentences.cite(words, "about", f"{site_of(words)}/{ABOUT}", month),       # the page is written with the newest edition
        "card": card(words, page["title"], f'{page["headline"]} {page["lead"]}', f"{site_of(words)}/{ABOUT}"),
    }


def written_entry(words: sentences.Words, e: corrections_module.Written, root: str) -> dict:
    """One entry of the corrections log that was written by hand, a correction or a rule change: what the template
    draws. Its words are the entry's own. The page adds the day, the kind and the label over each of its two sides:
    what was published and what stands now for a correction, and the rule before and now for a rule change."""
    page = words.raw("ui.corrections")
    first = page["entry"]["published" if e.kind == corrections_module.CORRECTION else "before"]
    return {
        "day": words.day(e.day), "kind": page["kinds"][e.kind]["term"], "headline": e.headline, "text": e.text, "by_hand": True,
        "sides": [{"label": label, "figure": side.figure, "unit": side.unit, "said": side.said} for label, side in zip((first, page["entry"]["now"]), e.sides)],
        "credit": e.credit or None, "links": [{"label": link.label, "href": root + link.page} for link in e.links],
        "rows": [], "others": None, "verdicts_heading": None, "verdicts": [], "data": None,
    }


def log_entry(words: sentences.Words, e, root: str) -> dict:
    """One entry of the corrections log: what the template draws. From a monthly pull's revision note, or written by hand."""
    if isinstance(e, corrections_module.Written):
        return written_entry(words, e, root)
    ui = words.raw("ui")
    fixed, status = ui["corrections"]["entry"], ui["brief"]["status"]
    said = sentences.correction(words, e)
    marks = {rules.HIGH: "high", rules.LOW: "low", rules.FEW: "ring"}     # the four marks a reading carries, as on a brief

    def side(label: str, r: corrections_module.Reading) -> dict:
        return {"label": label, "count": words.number(r.count), "mark": marks.get(r.status, "ink"), "status": status[r.status],
                "usual": sentences.usual_said(words, r)}

    rows = [{"label": fixed["offenses"], "count": words.number(e.offenses)}, {"label": fixed["calls"], "count": words.number(e.calls)}] if e.figures else []
    if e.detail:
        rows.append({"label": fixed["others"], "count": words.number(e.detail)})
    return {
        "day": words.day(e.day), "kind": ui["corrections"]["kinds"]["city"]["term"], "headline": said["headline"].text, "text": said["text"].text,
        "rows": rows, "others": said["others"].text if "others" in said else None,
        "verdicts_heading": said["verdicts"].text if "verdicts" in said else None,
        "verdicts": [{"who": v.zip_code or fixed["city"], "what": sentences.moved_verdict(words, v).text,
                      "sides": [side(fixed["published"], v.before), side(fixed["now"], v.after)]} for v in e.verdicts],
        "data": {"href": f"{root}{CORRECTIONS}/{e.data}", "label": said["data"].text} if "data" in said else None,
        "by_hand": False, "sides": [], "credit": None, "links": [],
    }


def corrections_context(counts, month: str, pulled: str, words: sentences.Words, logo: Path = LOGO, root: str = "../", entries=()) -> dict:
    """What the corrections log shows: its fixed words, its entries, newest first under the month of each, and the footer
    every page carries, dated by `month`, the newest edition. With no entry it says so. Its link to a receipt opens the
    one the front page leads into, and in a month with no flagged zip the list of every zip, in the front page's words."""
    ui = words.raw("ui")
    page = ui["corrections"]
    ed = edition.build(counts, month)
    lead = featured(ed)
    receipt = {"href": root + receipt_address(lead, month), "label": page["works"]["receipt"]} if lead else all_zips_link(words, len(ed.judged), month, root)
    last_day = f"{month}-{months.days_in(month):02d}"
    log = []
    # Newest first. On a day with both, a pull's entry comes before one written by hand, in whatever order they were handed in.
    for e in sorted(entries, key=lambda e: (e.day, not isinstance(e, corrections_module.Written)), reverse=True):
        name = words.month_year(e.day[:7])
        if not log or log[-1]["month"] != name:
            log.append({"month": name, "entries": []})
        log[-1]["entries"].append(log_entry(words, e, root))
    return {
        **shared(words, root), "title": page["title"], "home": root, "page": page, "postmark": plain_postmark(logo),
        "other_language": other_language(words, root, CORRECTIONS), "translated": translated(words, CORRECTIONS),
        "kinds": [page["kinds"][key] for key in ("correction", "city", "rule")],
        "works": [page["works"][key] for key in ("pull", "verdict", "erased", "problem")],
        "links": [receipt, {"href": root + "methods", "label": page["works"]["methods"]}],
        "log": log, "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
        "text_href": f"{root}{CORRECTIONS}.txt",
        "cite": sentences.cite(words, "corrections", f"{site_of(words)}/{CORRECTIONS}", month),       # the page is written with the newest edition
        "card": card(words, page["title"], f'{page["headline"]} {page["lead"]}', f"{site_of(words)}/{CORRECTIONS}"),
    }


def render_corrections(context: dict) -> str:
    return environment().get_template("corrections.html").render(**context)


def zips_context(counts, areas: dict, month: str, pulled: str, words: sentences.Words, logo: Path = LOGO, root: str = "../../", briefed=None) -> dict:
    """The list of every zip for a month: each zip with an offense on file, its count, its usual range and its reading,
    with a link to the city's own records. It is the receipt for the front page's count of zips, and in a month with no
    flagged zip the only one. The zips are grouped by reading and, within a reading, listed in the order of their
    numbers: never by count, which would be a ranking. `briefed` names every zip the site has a brief for, when that is
    not every zip: a row opens a brief only for one of them."""
    ed = edition.build(counts, month)
    said, ui = sentences.front_page(words, ed), words.raw("ui")
    name, year = words.month(month), months.split(month)[0]
    last_day = f"{month}-{months.days_in(month):02d}"
    has_brief = lambda zip_code: briefed is None or zip_code in briefed

    def row(zip_code: str) -> dict:
        v = ed.zips[zip_code]
        # A zip too few to judge gets its count and its usual range with no label and no bar, as a kind of call too
        # few to judge does on a brief: the bar would set the month against a range the rule does not judge it by.
        note = sentences.flagged_row(words, v).text if v.flagged else sentences.outside_row(words, v).text if v.outside \
            else sentences.inside_row(words, v).text if v.judged else sentences.usual_said(words, v.this)
        return {"zip": zip_code, "area": words.area(areas_module.named(areas[zip_code])) if areas.get(zip_code) else "",
                "count": words.number(v.this.count), "note": note, "bar": v.judged,
                "offenses": sentences.offenses(words, v.this.count), "few": not v.judged,       # for the copy as text
                "brief": root + brief_address(zip_code, month) if has_brief(zip_code) else None,
                "receipt": root + receipt_address(zip_code, month) if v.flagged else None,
                # Every row opens its zip's brief, where the site has one. A flagged zip's receipt is the link under it.
                "href": root + brief_address(zip_code, month) if has_brief(zip_code) else None,
                "how": root + receipt_address(zip_code, month) if v.flagged else None,
                # The city's records behind the count. A month with none on file has nothing to open. The page's link
                # opens the city's own table of them, and the copy as text gives the query, which a program can read.
                "records": records_address(zip_code, month, month) if v.this.count else None,
                "table": table_address(zip_code, month, month) if v.this.count else None, **range_bar(v)}

    # The front page's own order and its own labels: flagged high, flagged low, outside and not flagged, then what the
    # front page gives no row: inside, and too few to judge. A zip above its range and one below it share a group, as
    # they do on the front page, and each row's sentence says which.
    status, front = ui["brief"]["status"], ui["front"]
    parts = [(front["group_high"], (rules.HIGH,), None), (front["group_low"], (rules.LOW,), None),
             (front["group_outside"].format(month=name), (rules.ABOVE, rules.BELOW), words.raw("front.outside.note")),
             (status["inside"], (rules.INSIDE,), None), (status["few"], (rules.FEW,), ui["brief"]["read"]["few"])]
    # Within the group outside its range, above comes before below, as on the front page: the same rows in the same order.
    groups = [{"label": label, "note": note, "rows": [row(z) for side in which for z in sorted(ed.zips) if ed.zips[z].status == side]}
              for label, which, note in parts]

    def counted(zip_code: str) -> dict:
        """A zip's row in the page's data file: its count as a number, with every address its row on the page opens."""
        v = ed.zips[zip_code]
        return data_module.zip_row(zip_code, v, words.area(areas_module.named(areas[zip_code])) if areas.get(zip_code) else None,
                                   f"{site_of(words)}/{brief_address(zip_code, month)}" if has_brief(zip_code) else None,
                                   f"{site_of(words)}/{receipt_address(zip_code, month)}" if v.flagged else None,
                                   records_at_the_city=records_address(zip_code, month, month) if v.this.count else None)

    # The page's five groups under the file's own names, each in the page's order.
    named = ("unusually_high", "unusually_low", "outside_usual_range", "inside_usual_range", "too_few_to_judge")
    data_rows = {name: [counted(z) for side in which for z in sorted(ed.zips) if ed.zips[z].status == side] for name, (_, which, _) in zip(named, parts)}
    return {
        **shared(words, root), "month": month, "title": ui["zips"]["title"].format(month=name, year=year),
        "kicker": ui["zips"]["kicker"].format(month=name, year=year), "headline": said["headline"].text,
        "lead": front["box_all_text"].format(month=name), "edition": edition_label(words, month),
        "postmark": plain_postmark(logo), "home": root + front_address(month),
        "other_language": other_language(words, root, all_zips_address(month)), "translated": translated(words, all_zips_address(month)),
        "groups": [group for group in groups if group["rows"]], "bar_caption": front["bar_caption"].format(month=name),
        "dates": [line.text for line in sentences.dates(words, last_day, pulled)], "source": ui["zips"]["source"],
        "today": sentences.today(words, pulled).text,       # once, for every row's link to the city's records
        "text_href": f"{root}{all_zips_address(month)}.txt",
        "cite": sentences.cite(words, "zips", f"{site_of(words)}/{all_zips_address(month)}", month),
        "card": card(words, ui["zips"]["title"].format(month=name, year=year), f'{said["headline"].text} {front["box_all_text"].format(month=name)} {sentences.ranking(words)}',
                     f"{site_of(words)}/{all_zips_address(month)}"),
        "data": data_module.every_zip(words, said, data_rows, {name: note for name, (_, _, note) in zip(named, parts) if note},
                                      {**site_addresses(all_zips_address(month), site_of(words)), "offenses_file": DATASET}, month, last_day, pulled),
        "data_href": f"{root}{all_zips_address(month)}.json",
    }


def render_zips(context: dict) -> str:
    return environment().get_template("zips.html").render(**context)


def render_about(context: dict) -> str:
    return environment().get_template("about.html").render(**context)


def not_found_context(month: str, pulled: str, words: sentences.Words, logo: Path = LOGO) -> dict:
    """What the not-found page shows: fixed words, the way back to the front page and the footer every page carries,
    dated by `month`, the newest edition.

    The host serves this one file at whatever address was asked for, however deep, so every link in it starts at the
    top of the site and none is written from where the page sits."""
    ui = words.raw("ui")
    page = ui["notfound"]
    last_day = f"{month}-{months.days_in(month):02d}"
    return {
        **shared(words, TOP), "title": page["title"], "home": TOP, "page": page, "postmark": plain_postmark(logo),
        "other_language": other_language(words, TOP, front_address(month)), "translated": translated(words, "404.html"),
        "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
    }


def render_not_found(context: dict) -> str:
    return environment().get_template("notfound.html").render(**context)


def environment() -> Environment:
    return Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]),
                       undefined=StrictUndefined, keep_trailing_newline=True)


def render_front(context: dict) -> str:
    return environment().get_template("front.html").render(**context)


def build_front(counts_path, areas_path, month: str, pulled: str, out, language: str = "en", logo: Path = LOGO,
                fonts: Path | None = None, latest: bool = False, types_path=None, reports_path=None, briefed=None, editions=None,
                revisions=None, city_types_path=None, by_hand=None, calls_path=None, other_site: str | None = None) -> list:
    """Write a month's front page, its map and the site's shared files under `out`. Returns the files written.

    With a table of counts by type, a receipt is written for each flagged zip as well, and one for the whole city in a
    month when its own total is flagged. That one reads the city's offenses by type from `city_types_path`, or adds them
    up from the table by type when it holds every zip. `briefed` names every zip the site has a brief for, when that is
    not every zip: a row opens a brief only for one of them. `revisions` is the folder of revision notes the corrections
    log is written from, and `by_hand` the folder of its entries written by hand, when they are not the checkout's own.
    `calls_path` is the table of calls by zip and month: with it the zip box can tell a zip with calls and no offenses
    from one the city's files hold nothing for.
    """
    out = Path(out)
    counts, areas, words = counts_module.load(counts_path), areas_module.load(areas_path), site_words(language, other_site)
    # Every zip with a call on file up to this edition's month, for the zip box.
    called = None if calls_path is None else {zip_code for zip_code, series in counts_module.load(calls_path).by_zip.items()
                                              if any(count and m <= month for m, count in series.items())}
    written = []

    def write(path: Path, text: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        written.append(path)

    context = front_context(counts, areas, month, pulled, words, logo, briefed=briefed, editions=editions, called=called)
    write(out / month / "map.svg", context["map"]["svg"])
    write(out / month / "index.html", render_front(context))
    # Each page that follows has its copy as plain text beside it, as a brief and a receipt do (sazips/site/copies.py).
    write(out / f"{month}.txt", copies.front(context, site_of(words), month))
    write(out / f"{month}.json", data_module.dumps(context["data"]))      # and its data file, as a brief has
    # The list of every zip: the receipt for the page's count of zips, and in a month with no flag the only one.
    listed = zips_context(counts, areas, month, pulled, words, logo, briefed=briefed)
    write(out / all_zips_address(month) / "index.html", render_zips(listed))
    write(out / f"{all_zips_address(month)}.txt", copies.zips(listed, site_of(words), all_zips_address(month)))
    write(out / f"{all_zips_address(month)}.json", data_module.dumps(listed["data"]))
    if types_path:   # a receipt, and its copy as plain text, for each zip the month flags
        types = counts_module.load_types(types_path, "offenses")
        reports = counts_module.load_reports(reports_path) if reports_path else {}
        ed = edition.build(counts, month)
        for zip_code in ed.flagged:
            receipt = receipt_context(counts, areas, types, reports, zip_code, month, pulled, words, logo)
            write(out / zip_code / month / "offenses" / "index.html", render_receipt(receipt))
            write(out / zip_code / month / "offenses.txt", receipt["text"])
            write(out / zip_code / month / "offenses.json", data_module.dumps(receipt["data"]))
        if ed.city.flagged:      # and one for the whole city, in a month when its own total is flagged
            by_type = counts_module.load_city_types(city_types_path) if city_types_path else counts_module.city_types(types)
            receipt = city_receipt_context(counts, by_type, month, pulled, words, logo)
            write(out / city_receipt_address(month) / "index.html", render_receipt(receipt))
            write(out / f"{city_receipt_address(month)}.txt", receipt["text"])
            write(out / f"{city_receipt_address(month)}.json", data_module.dumps(receipt["data"]))
    if latest:   # the newest edition is also the site's first page
        write(out / "index.html", render_front(front_context(counts, areas, month, pulled, words, logo, root="", map_src=f"{month}/map.svg",
                                                             briefed=briefed, editions=editions, called=called)))
        # And the site gets its not-found page with it. A site uploaded without one has every wrong address answered
        # with the first page, as if the address were right.
        write(out / NOT_FOUND, render_not_found(not_found_context(month, pulled, words, logo)))
        # The About page is the site's too, and needs no table: every page's footer links to it.
        about = about_context(month, pulled, words, logo)
        write(out / ABOUT / "index.html", render_about(about))
        write(out / f"{ABOUT}.txt", copies.about(about, site_of(words), ABOUT))
        # And the corrections log, which the dates line of every page points to: one entry for each revision note, and
        # beside the page the file each entry links to, which lists every count that differed.
        notes = Path(revisions) if revisions else REVISIONS
        entries = corrections_module.read(notes)
        # And one for each correction or rule change, which is written by hand: a pull's entry first on a day with both.
        hand = corrections_module.written(Path(by_hand) if by_hand else ENTRIES, language)
        log = corrections_context(counts, month, pulled, words, logo, entries=[*entries, *hand])
        write(out / CORRECTIONS / "index.html", render_corrections(log))
        write(out / f"{CORRECTIONS}.txt", copies.corrections(log, site_of(words), CORRECTIONS))
        for e in entries:
            if e.data:
                shutil.copy(notes / e.data, out / CORRECTIONS / e.data)
                written.append(out / CORRECTIONS / e.data)
    for name in ("site.css", "site.js"):
        write(out / "assets" / name, (HERE / "static" / name).read_text(encoding="utf-8"))
    # The icons have no words in them and are the same for every language. The picture a shared link's card shows says
    # the site's line, and is the cut drawn for the site's language.
    for name, source in (*((name, Path(logo) / name) for name in ICONS), (SHARE, drawn(logo, language, SHARE))):
        if source.exists():
            shutil.copy(source, out / name)
            written.append(out / name)
    if fonts:    # the faces are open-licensed and served from the site itself, never from a third party
        (out / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
        for name in FONTS:
            shutil.copy(Path(fonts) / name, out / "assets" / "fonts" / Path(name).name)
            written.append(out / "assets" / "fonts" / Path(name).name)
    return written


def build_briefs(tables: brief_module.Tables, areas_path, month: str, pulled: str, out, zips=None, language: str = "en", logo: Path = LOGO,
                 briefed=None, locators=coverage_module.MEASURED, other_site: str | None = None) -> list:
    """Write a brief, its copy as plain text and its map, for each zip named, or for every zip the wait table holds. Returns the files written.

    `briefed` names every zip the site has a brief for, when the wait table does not hold them all: on a brief's map,
    a bordering zip is a link only when it is one of them.
    """
    out, areas, words = Path(out), areas_module.load(areas_path), site_words(language, other_site)
    written = []
    for zip_code in sorted(zips or {key[0] for key in tables.waits.cells}):
        b = brief_module.build(tables, zip_code, month)
        locator = maps.load_locator(zip_code, locators)
        context = brief_context(b, tables, areas, pulled, words, logo, locator=locator, briefed=briefed)
        pages = [(out / zip_code / month / "index.html", render_brief(context)), (out / zip_code / f"{month}.txt", context["text"]),
                 (out / zip_code / f"{month}.json", data_module.dumps(context["data"])),
                 (out / locator_address(zip_code), locator.picture.read_text(encoding="utf-8"))]
        if b.calls.flagged:     # every flag gets a receipt: the one for the zip's calls, and its copy as plain text
            receipt = calls_receipt_context(b, tables, areas, pulled, words, logo)
            pages += [(out / calls_receipt_address(zip_code, month) / "index.html", render_receipt(receipt)),
                      (out / f"{calls_receipt_address(zip_code, month)}.txt", receipt["text"]),
                      (out / f"{calls_receipt_address(zip_code, month)}.json", data_module.dumps(receipt["data"]))]
        for kind, by_officers in flagged_kinds(b):      # and one for each kind of call the rule flags
            receipt = kind_receipt_context(b, kind, by_officers, tables, areas, pulled, words, logo)
            at = kind_receipt_address(zip_code, month, kind.name)
            pages += [(out / at / "index.html", render_receipt(receipt)), (out / f"{at}.txt", receipt["text"]),
                      (out / f"{at}.json", data_module.dumps(receipt["data"]))]
        for path, text in pages:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            written.append(path)
    return written


BRIEF_TABLES = ("types", "groups", "calls", "kinds", "waits", "outcomes", "starts")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build the front page for one month.")
    parser.add_argument("counts", help="CSV of offenses by zip and month")
    parser.add_argument("areas", help="CSV of records by zip and service area for the last 12 months")
    parser.add_argument("month", help="the month to build, YYYY-MM")
    parser.add_argument("--pulled", required=True, help="the day the city's files were pulled, YYYY-MM-DD")
    parser.add_argument("--out", default="build", help="where to write the site (default: build)")
    parser.add_argument("--logo", default=str(LOGO), help="folder with the mark and icon files")
    parser.add_argument("--language", default="en", choices=sorted(SITES), help="the language to build the site in (default: en). Each language "
                                                                                 "is a site of its own: give each its own --out")
    parser.add_argument("--other-site", type=site_address, metavar="ADDRESS",
                        help="where the site in the other language is served, as in https://es.sazips.com: each page's language link "
                             "opens the same page there. Not told, a Spanish page names sazips.com, and an English page's link stays "
                             "under es/ on its own site, which opens the not-found page")
    parser.add_argument("--fonts", help="folder of @fontsource-variable packages to copy the faces from")
    parser.add_argument("--latest", action="store_true", help="this is the newest edition: also write it as the site's first page, with the "
                                                              "site's not-found page, and, with the tables a brief needs, write the "
                                                              "methods page and the questions page from it")
    parser.add_argument("--types", help="CSV of offenses by zip, month and type: with it, a receipt is written for each flagged zip")
    parser.add_argument("--reports", help="CSV of police reports by zip and month, for the receipts")
    parser.add_argument("--groups", help="CSV of the city's class for each type of offense (scripts/fetch_offense_groups.py). "
                                         "With --types, this and the five tables below, briefs are written")
    parser.add_argument("--city-types", help="CSV of the whole city's offenses by type and month. Needed when --types does not hold every zip")
    parser.add_argument("--calls", help="CSV of calls by zip and month")
    parser.add_argument("--kinds", help="CSV of calls by zip, month and kind")
    parser.add_argument("--waits", help="CSV of calls by the seconds they waited (scripts/fetch_call_tables.py)")
    parser.add_argument("--outcomes", help="CSV of calls by how they ended")
    parser.add_argument("--starts", help="CSV, for the whole city, of calls by whether an officer started them")
    parser.add_argument("--city-waits", help="CSV of the whole city's waits, summed (scripts/city_waits.py). Needed when --waits does not hold every zip")
    parser.add_argument("--briefs", nargs="*", metavar="ZIP", help="the zips to write a brief for (default: every zip in --waits)")
    parser.add_argument("--has-brief", nargs="*", metavar="ZIP", help="every zip the site has a brief for: on a brief's map a bordering zip, and "
                                                                      "on the front page a zip's row, is a link only when it has one. "
                                                                      "Needed when --waits does not hold every zip")
    parser.add_argument("--revisions", help="folder of revision notes the corrections log is written from (default: published/revisions)")
    parser.add_argument("--entries", help="folder of the corrections log's entries written by hand (default: published/entries)")
    parser.add_argument("--editions", nargs="*", metavar="MONTH", help="every edition the site has, YYYY-MM: the month picker lists them. "
                                                                        "Needed when the counts stop at this month (default: every "
                                                                        "month in the counts that the rule can judge)")
    args = parser.parse_args(argv)
    given = [name for name in BRIEF_TABLES if name != "types" and getattr(args, name)]
    if given and (len(given) != len(BRIEF_TABLES) - 1 or not args.types):
        parser.error("a brief needs all of " + ", ".join("--" + name for name in BRIEF_TABLES))
    try:
        written = build_front(args.counts, args.areas, args.month, args.pulled, args.out, logo=Path(args.logo),
                              fonts=Path(args.fonts) if args.fonts else None, latest=args.latest,
                              types_path=args.types, reports_path=args.reports, briefed=args.has_brief or args.briefs or None,
                              editions=args.editions or None, revisions=args.revisions, city_types_path=args.city_types,
                              by_hand=args.entries, calls_path=args.calls, language=args.language, other_site=args.other_site)
        if given:
            tables = load_tables(args.counts, args.calls, args.types, args.groups, args.kinds, args.waits, args.outcomes, args.starts,
                                 args.city_types, args.city_waits)
            written += build_briefs(tables, args.areas, args.month, args.pulled, args.out, zips=args.briefs, logo=Path(args.logo),
                                    briefed=args.has_brief, language=args.language, other_site=args.other_site)
            if args.latest:     # pages that are the site's, not a month's: rebuilding an older month must not put its figures there
                briefed = args.has_brief or args.briefs or sorted({key[0] for key in tables.waits.cells})
                written += build_methods(tables, args.month, args.pulled, args.out, logo=Path(args.logo), briefed=briefed,
                                         editions=args.editions or None, language=args.language, other_site=args.other_site)
                written += build_questions(tables, args.month, args.pulled, args.out, briefed, logo=Path(args.logo), language=args.language, other_site=args.other_site)
    except (rules.NotEnoughHistory, brief_module.NoBrief, corrections_module.LogError, FileNotFoundError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    print(f"{len(written)} files written under {args.out}")
    return 0
