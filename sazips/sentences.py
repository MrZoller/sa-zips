"""Fill the site's sentences from the rule's verdicts.

The words live in sazips/strings/<language>.toml. This module picks which
sentence fits and fills in its figures, and does nothing else: no model writes
or rewrites a sentence, so the same counts always give the same words. Decided
November 25, 2026; docs/sentences.md shows every sentence with a real example.

Each function returns a Line or several. A Line carries its text and the key
of the string it came from, which is how a test, the catalogue or a reviewer
can tell which sentence was chosen.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from . import months, rules
from .edition import Edition

STRINGS = Path(__file__).parent / "strings"
CALLOUTS = 3                       # a page calls out at most three things
EXACT = Fraction(15, 1000)         # a share within 1.5 points of a plain fraction is said without "about"
OUTSIDE = (rules.ABOVE, rules.BELOW, rules.HIGH, rules.LOW)


@dataclass(frozen=True)
class Line:
    key: str
    text: str

    def __str__(self) -> str:
        return self.text


def capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def percent(this: int, base: int) -> int:
    """How far `this` is from `base`, as a whole percent, halves rounded up."""
    return int(Fraction(abs(this - base) * 100, base) + Fraction(1, 2))


def minutes(seconds: int) -> int:
    """Seconds as whole minutes, halves rounded up."""
    return (int(seconds) + 30) // 60


class Words:
    """One language's strings, and the few ways a figure is turned into words."""

    def __init__(self, table: dict):
        self.table = table

    @classmethod
    def load(cls, language: str = "en") -> "Words":
        with open(STRINGS / f"{language}.toml", "rb") as handle:
            return cls(tomllib.load(handle))

    def raw(self, key: str) -> str:
        value = self.table
        for part in key.split("."):
            value = value[part]
        return value

    def line(self, key: str, **fields) -> Line:
        return Line(key, self.raw(key).format(**fields))

    def keys(self, table=None, prefix: str = ""):
        """Every string's key, in the file's order."""
        for name, value in (self.table if table is None else table).items():
            if isinstance(value, dict):
                yield from self.keys(value, f"{prefix}{name}.")
            elif isinstance(value, str):
                yield prefix + name

    def number(self, n: int) -> str:
        return f"{n:,}"

    def count(self, n: int) -> str:
        """A count of zips, kinds or months: a word up to ten, digits beyond."""
        words = self.raw("numbers.words")
        return words[n] if 0 <= n < len(words) else self.number(n)

    def month(self, month: str) -> str:
        return self.raw("months.names")[months.split(month)[1] - 1]

    def day(self, iso: str) -> str:
        """"2026-10-31" as the language writes a date."""
        year, month, day = (int(part) for part in iso.split("-"))
        return self.raw("dates.day").format(month=self.raw("months.names")[month - 1], day=day, year=year)

    def listed(self, names: list) -> str:
        """Names in a row: "78209, 78231 and 78259"."""
        names = list(names)
        if len(names) < 2:
            return "".join(names)
        return self.raw("lists.comma").join(names[:-1]) + self.raw("lists.last") + names[-1]

    def area(self, areas: list) -> str:
        """ "Northwest patrol area", from the city's own names for the one or two areas a row names."""
        names = [self.raw("areas.names").get(area, area.title()) for area in areas]
        return self.raw("areas.one").format(a=names[0]) if len(names) == 1 else self.raw("areas.two").format(a=names[0], b=names[1])

    def fraction(self, share: Fraction, things: str) -> str:
        """A share as the nearest plain fraction: "two of every three calls"."""
        table = self.raw("fractions")
        nearest = min((key for key in table if "/" in key), key=lambda key: abs(Fraction(key) - share))
        text = table[nearest].format(things=things)
        return text if abs(Fraction(nearest) - share) <= EXACT else table["about"].format(fraction=text)


def usual(words: Words, reading: rules.Reading) -> dict:
    return {"count": words.number(reading.count), "low": words.number(reading.usual_low), "high": words.number(reading.usual_high)}


def direction(v: rules.Verdict) -> str | None:
    """Against the same month a year earlier: "up", "down", "level", or None with nothing to compare."""
    if not v.year_ago:
        return None
    if percent(v.this.count, v.year_ago) == 0:
        return "level"
    return "up" if v.this.count > v.year_ago else "down"


def change(words: Words, v: rules.Verdict) -> str | None:
    """ "down 9% from last October", or None when there is no year-ago count."""
    way = direction(v)
    if way is None:
        return None
    return words.raw(f"change.{way}").format(percent=percent(v.this.count, v.year_ago), month=words.month(v.this.month))


def city_change(words: Words, v: rules.Verdict, city: rules.Verdict | None) -> str:
    """What follows a zip's change to set it beside the city's: ", against 5% citywide"."""
    if city is None or direction(city) is None:
        return ""
    way = direction(city)
    key = "same" if way == direction(v) and way != "level" else way
    return words.raw(f"city_change.{key}").format(percent=percent(city.this.count, city.year_ago))


# ------------------------------------------------------------------ front page

def headline(words: Words, ed: Edition) -> Line:
    fields = {"judged": words.count(len(ed.judged)), "normal": words.count(len(ed.normal)), "month": words.month(ed.month),
              "Flagged": capital(words.count(len(ed.flagged)))}
    key = "all" if not ed.flagged else "one" if len(ed.flagged) == 1 else "some"
    return words.line(f"front.headline.{key}", **fields)


def city_line(words: Words, ed: Edition) -> Line:
    return words.line(f"front.city.{ed.city.status}", change=change(words, ed.city), **usual(words, ed.city.this))


def with_city(words: Words, ed: Edition) -> Line | None:
    """The one sentence that says the flagged zips moved with the city. None when there is nothing to say."""
    if not (ed.city_outside and ed.flagged):
        return None
    side = "low" if ed.city.this.side == rules.BELOW else "high"
    flagged, moved = len(ed.flagged), len(ed.flagged_with_city)
    key = "none" if moved == 0 else "some" if moved < flagged else "one" if flagged == 1 else "both" if flagged == 2 else "all"
    return words.line(f"front.with_city.{side}.{key}", flagged=words.count(flagged), With=capital(words.count(moved)))


def flagged_row(words: Words, v: rules.Verdict) -> Line:
    return words.line(f"front.row.flagged.{v.status}", last_month=words.month(v.last.month), **usual(words, v.this))


def no_longer_row(words: Words, v: rules.Verdict, was: str) -> Line:
    return words.line(f"front.row.no_longer.{was}.{v.status}", last_month=words.month(v.last.month),
                      month=words.month(v.this.month), **usual(words, v.this))


def outside_row(words: Words, v: rules.Verdict) -> Line:
    again = "_again" if v.last.side == v.this.side else ""
    return words.line(f"front.row.outside.{v.status}{again}", last_month=words.month(v.last.month), **usual(words, v.this))


def rest(words: Words, ed: Edition) -> Line:
    """ "Everything else": the zips the page does not name."""
    outside, month = len(ed.outside), words.month(ed.month)
    if ed.flagged:
        key = "none" if outside == 0 else "one" if outside == 1 else "some"
        return words.line(f"front.rest.flags.{key}", normal=words.count(len(ed.normal)), Outside=capital(words.count(outside)), month=month)
    if outside == 0:
        return words.line("front.rest.quiet.all", judged=words.count(len(ed.judged)))
    return words.line("front.rest.quiet.other", inside=words.count(len(ed.judged) - outside))


def teaser(words: Words, v: rules.Verdict) -> Line:
    return words.line(f"front.teaser.{v.status}", last_month=words.month(v.last.month), month=words.month(v.this.month))


def map_alt(words: Words, ed: Edition) -> Line:
    """What the map shows, in words, for a reader who cannot see it."""
    month = words.month(ed.month)
    if ed.flagged:
        parts = [words.raw(f"front.map.alt_{side}").format(zips=words.listed(z for z in ed.flagged if ed.zips[z].status == side))
                 for side in (rules.HIGH, rules.LOW) if any(ed.zips[z].status == side for z in ed.flagged)]
        return words.line("front.map.alt_flags", flags=" ".join(parts), normal=words.count(len(ed.normal)))
    if not ed.outside:
        return words.line("front.map.alt_quiet_none", judged=words.count(len(ed.judged)))
    key = "alt_quiet_one" if len(ed.outside) == 1 else "alt_quiet"
    return words.line(f"front.map.{key}", Outside=capital(words.count(len(ed.outside))), month=month, zips=words.listed(ed.outside))


def bars_label(words: Words, zip_code: str, v: rules.Verdict) -> Line:
    """What the small chart over a receipt's teaser shows, in words."""
    return words.line(f"front.bars.{v.status}", zip=zip_code, last_month=words.month(v.last.month), month=words.month(v.this.month))


def front_page(words: Words, ed: Edition) -> dict:
    """Every filled sentence on a front page. A value is a Line, None, or a dict of Lines by zip."""
    quiet = not ed.flagged
    return {
        "headline": headline(words, ed),
        "city": city_line(words, ed),
        "map_alt": map_alt(words, ed),
        "bars": {z: bars_label(words, z, ed.zips[z]) for z in ed.flagged},
        "with_city": with_city(words, ed),
        "flagged": {z: flagged_row(words, ed.zips[z]) for z in ed.flagged},
        "teaser": {z: teaser(words, ed.zips[z]) for z in ed.flagged},
        "no_longer": {z: no_longer_row(words, ed.zips[z], ed.flagged_last_month[z]) for z in ed.no_longer_unusual},
        # The zips outside their range are listed only in a month with no flags.
        "outside_note": words.line("front.outside.note") if quiet and ed.outside else None,
        "outside": {z: outside_row(words, ed.zips[z]) for z in ed.outside} if quiet else {},
        "rest": rest(words, ed),
    }


def dates(words: Words, last_day: str, pulled: str) -> list:
    return [words.line("dates.records", last_day=words.day(last_day), pulled=words.day(pulled)), words.line("dates.changes")]


# ----------------------------------------------------------------------- brief

def measure(words: Words, name: str, v: rules.Verdict, city: rules.Verdict | None = None) -> Line:
    """Sentence 1 or 2 of a brief: `name` is "crime" or "calls"."""
    fields = dict(usual(words, v.this), last_month=words.month(v.last.month), month=words.month(v.this.month))
    key = v.status
    if key == rules.INSIDE:
        moved = change(words, v)
        if moved is None:
            key = "inside_plain"
        else:
            fields.update(change=moved, city=city_change(words, v, city))
    elif key in (rules.ABOVE, rules.BELOW) and v.last.side == v.this.side:
        key += "_again"
    return words.line(f"brief.{name}.{key}", **fields)


def departure(v: rules.Verdict) -> float:
    """How far this month sits from the 12-month average, in standard deviations."""
    return abs(float(v.this.per_day - v.average_per_day)) / v.spread_per_day if v.spread_per_day else float("inf")


def kinds(words: Words, verdicts: list) -> Line:
    """Sentence 3: `verdicts` is a list of (name as it reads in a sentence, Verdict), one per kind of call."""
    judged = [(name, v) for name, v in verdicts if v.judged]
    out = sorted(((name, v) for name, v in judged if v.status in OUTSIDE), key=lambda pair: -departure(pair[1]))
    if not judged:
        return words.line("brief.kinds.none")
    if not out:
        key = "inside_one" if len(judged) == 1 else "inside_both" if len(judged) == 2 else "inside_all"
        return words.line(f"brief.kinds.{key}", judged=words.count(len(judged)))
    items = [words.raw(f"brief.kinds.item.{v.status}").format(name=name, **usual(words, v.this)) for name, v in out[:CALLOUTS]]
    if len(items) == 2:
        items = [words.raw("lists.two").format(a=items[0], b=items[1])]
    elif len(items) == 3:
        items = [words.raw("lists.three").format(a=items[0], b=items[1], c=items[2])]
    key = "out_one" if len(out) == 1 else "out_some" if len(out) <= CALLOUTS else "out_many"
    return words.line(f"brief.kinds.{key}", Outside=capital(words.count(len(out))), items=items[0])


def wait(words: Words, median_seconds: int | None, slowest_seconds: int | None) -> Line:
    """Sentence 4: the median non-emergency wait and the 90th percentile, in seconds. None when too few are timed."""
    if median_seconds is None:
        return words.line("brief.wait.few")
    return words.line("brief.wait.typical", median=minutes(median_seconds), slowest=minutes(slowest_seconds))


def outcome(words: Words, endings: dict) -> Line:
    """Sentence 5: `endings` counts calls by how they ended: "no_report", "report" and "cancelled"."""
    total = sum(endings.values())
    most = max(endings, key=endings.get)
    share = words.fraction(Fraction(endings[most], total), words.raw("things.calls"))
    return words.line(f"brief.outcome.{most}", Fraction=capital(share))


def brief(words: Words, crime, calls, city_crime, city_calls, call_kinds, median_seconds, slowest_seconds, endings) -> list:
    """ "The month in five sentences" for a zip whose reported crime can be judged."""
    return [measure(words, "crime", crime, city_crime), measure(words, "calls", calls, city_calls),
            kinds(words, call_kinds), wait(words, median_seconds, slowest_seconds), outcome(words, endings)]


def small_brief(words: Words, crime: rules.Verdict, calls: rules.Verdict) -> list:
    """The lead of a brief for a zip whose reported crime is too few to judge."""
    month, count, ago = words.month(crime.this.month), crime.this.count, crime.year_ago
    lines = [words.line("small.count." + ("none" if count == 0 else "one" if count == 1 else "other"), count=words.number(count), month=month),
             words.line(f"small.range.{crime.this.side}", **usual(words, crime.this))]
    if ago:
        gap = abs(count - ago)
        key = "same" if gap == 0 else ("more" if count > ago else "fewer") + ("_one" if gap == 1 else "")
        lines.append(words.line(f"small.swing.{key}", month=month, year_ago=words.number(ago),
                                difference=words.count(gap), percent=percent(count, ago)))
    lines.append(words.line("small.calls.never"))
    lines.append(words.line(f"small.calls.{calls.status}", month=month, **usual(words, calls.this)))
    return lines
