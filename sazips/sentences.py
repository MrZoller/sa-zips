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

from . import corrections, months, rules
from . import outcomes as outcomes_module
from . import waits as waits_module
from .brief import PERCENT_FROM, in_percent
from .kinds import called_out
from .edition import Edition

STRINGS = Path(__file__).parent / "strings"
CALLOUTS = 3                       # a page calls out at most three things
FOLD = 8                           # rows of a long list a phone shows before "Show all": room, so a fold and never a cut

# The plain names on file that are out of use, by the city's name for each kind of call: a name that reads a short
# form in the city's label that the city has not confirmed. The site shows the city's own name for such a kind, in
# every language, as it does for a kind it has no name for, and the name stays in the strings files, English and
# Spanish. Seven names were here from launch, by the owner's choice of December 8, 2026: "Officer" in two, "Res",
# "EMS", "Child Protect Serv", "AOA" and "Prim". The city confirmed all seven as the site words them, in its answer of
# December 21, 2026, and they are in use again, so the list is empty. A name comes back by a pull request of its own
# that takes it off this list. Never put a reading on the site that the city has not confirmed: name it here
# (docs/spec.md, "Plain names", "The launch does not wait for the answer" and "The city's answer").
UNCONFIRMED = frozenset()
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


def rate(value, places: int = 1) -> str:
    """A count per day, halves rounded up: "13.3". It has one decimal everywhere but in a methods example whose
    figures would read alike at one (`methods.Example.places`)."""
    scale = 10 ** places
    whole = int(Fraction(value) * scale + Fraction(1, 2))
    return f"{whole // scale}.{whole % scale:0{places}d}"


def minutes(seconds: int) -> int:
    """Seconds as whole minutes, halves rounded up."""
    return (int(seconds) + 30) // 60


# The languages the site is written in, the original first. Each is a site of its own (sazips/site/build.py, `SITES`),
# and each has its own cut of the two pictures that have words in them (scripts/mkmark.py, scripts/mkshare.py).
LANGUAGES = ("en", "es")


class Words:
    """One language's strings, and the few ways a figure is turned into words.

    `other_site` is where the site in the other language is served, when a build is told (sazips/site/build.py,
    `--other-site`): the address a page's language link opens. It is no word, and rides here because a page is
    built from its words and nothing else that says which site it is for."""

    def __init__(self, table: dict, language: str = "en"):
        self.table, self.language, self.other_site = table, language, None

    @classmethod
    def load(cls, language: str = "en") -> "Words":
        """English is its file as it is. Spanish is its file laid over the English one it was written from, and is
        refused while a part of it waits on the owner or a string of it is still the English one (sazips/spanish.py)."""
        if language != "en":
            from . import spanish       # not at the top: that module is built on this one
            return spanish.site(language)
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

    def spelled(self, n: int) -> str:
        """A count that opens a sentence, as a word up to twenty: "sixteen". Digits beyond."""
        words = self.raw("numbers.words") + self.raw("numbers.teens")
        return words[n] if 0 <= n < len(words) else self.number(n)

    def month(self, month: str) -> str:
        return self.raw("months.names")[months.split(month)[1] - 1]

    def month_year(self, month: str, short: bool = False) -> str:
        """ "September 2026", or "Sep 2026" for an axis."""
        year, number = months.split(month)
        name = self.raw("months.short.names" if short else "months.names")[number - 1]
        return self.raw("dates.month_short" if short else "dates.month").format(month=name, year=year)

    def days(self, first: str, last: str) -> str:
        """A run of days between two months, first day to last: "September 1 to October 31, 2026"."""
        (first_year, first_month), (last_year, last_month) = months.split(first), months.split(last)
        names = self.raw("months.names")
        if first_year == last_year:
            return self.raw("dates.span_year").format(first_month=names[first_month - 1], first_day=1, last_month=names[last_month - 1],
                                                      last_day=months.days_in(last), year=last_year)
        return self.raw("dates.span").format(first=self.day(f"{first}-01"), last=self.day(f"{last}-{months.days_in(last):02d}"))

    def offense(self, city_name: str) -> dict:
        """The site's plain name for one of the city's offense groups, as a label and inside a sentence. A name with
        no form of its own for a sentence is said as its label with a small first letter, as a kind of call is."""
        named = self.raw("names.offenses").get(city_name)
        if named is None:
            return {"label": city_name, "said": city_name}
        return {"said": named["label"][0].lower() + named["label"][1:], **named}

    def named(self, city_name: str) -> str:
        """A type of offense as a sentence names it: "theft" in English, and "los hurtos" in a language whose nouns
        take an article, which the name's gender and number pick (`receipt.types.named`)."""
        offense = self.offense(city_name)
        form = "_".join(word for word in ("feminine", "plural") if offense.get(word)) or "one"
        return self.raw("receipt.types.named")[form].format(said=offense["said"])

    def calls(self) -> dict:
        """The plain names for kinds of call that the site uses, by the city's name for each: every one on file but
        those whose reading the city has not confirmed (`UNCONFIRMED`)."""
        return {city_name: named for city_name, named in self.raw("names.calls").items() if city_name not in UNCONFIRMED}

    def call(self, city_name: str) -> dict:
        """The site's plain name for one of the city's kinds of call, as a label and inside a sentence. A kind the
        site has no name in use for keeps the city's own."""
        named = self.calls().get(city_name)
        if named is None:
            return {"label": city_name, "said": city_name}
        plain = {"label": named["label"], "said": named.get("said", named["label"][0].lower() + named["label"][1:])}
        if "counted" in named:      # how a count of it reads, for a name that cannot take a number in front of it
            plain["counted"] = named["counted"]
        return plain

    def hour(self, hour: int, said: bool = False) -> str:
        """An hour of the day, 0 to 23, as the language writes it: "1 pm". `said` when it stands inside a sentence,
        where a language may write it another way than on a chart's axis."""
        return self.raw("brief.hours.said" if said else "hours.names")[hour]

    def day(self, iso: str) -> str:
        """"2026-10-31" as the language writes a date."""
        year, month, day = (int(part) for part in iso.split("-"))
        return self.raw("dates.day").format(month=self.raw("months.names")[month - 1], day=day, year=year)

    def listed(self, names: list) -> str:
        """Names in a row: "78209, 78231 and 78259".

        A name that holds the joining word itself, as "forgery and counterfeiting" does, would run into the name
        beside it: "vehicle theft and forgery and counterfeiting". So when any name in the row holds that word, the
        last name takes a comma before the joining word as well: "vehicle theft, and forgery and counterfeiting".
        The comma and the word are the language's own, and the word counts only when it stands alone in a name.
        """
        names = list(names)
        if len(names) < 2:
            return "".join(names)
        comma, last = self.raw("lists.comma"), self.raw("lists.last")
        if any(last.strip().lower() in name.lower().split() for name in names):
            last = comma.rstrip() + last
        return comma.join(names[:-1]) + last + names[-1]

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


def flat(reading: rules.Reading) -> str | None:
    """How a usual range is said when all 12 months had the same count: "none" for no count at all, "flat" for one number."""
    if reading.usual_low != reading.usual_high:
        return None
    return "none" if reading.usual_high == 0 else "flat"


def usual_said(words: Words, reading: rules.Reading) -> str:
    """A usual range beside a count in a list: "usual 31 to 57", and "usually 4" or "usually none" for a range with one number in it."""
    return words.raw(f"usual.{flat(reading) or 'range'}").format(**usual(words, reading))


def offenses(words: Words, count: int) -> str:
    """A count of offenses with its noun: "1 offense", "82 offenses"."""
    return words.raw("brief.reported.offenses." + ("one" if count == 1 else "other")).format(count=words.number(count))


LIFELINE = "suicide"     # a kind of call is one the lifeline's line goes with when the city's name for it says this


def lifeline(words: Words, kinds) -> str | None:
    """Where to call, on a page that gives a count of suicide calls: one fixed line, the same on every such page, by
    the owner's choice of December 8, 2026. `kinds` are the city's names for the kinds of call the page lists with a
    count: "Suicide" and "Suicide In Progress" are the two today, and a kind the city adds with the word is one too.
    It says nothing of the count and nothing of why."""
    return words.raw("ui.brief.kinds.lifeline") if any(LIFELINE in name.lower() for name in kinds) else None


def counted(words: Words, city_name: str, count: int) -> str:
    """A count of one kind of call as a sentence says it: "29 assist the public calls", "1 fight call", "328 hang-up calls to 911"."""
    named = words.call(city_name)
    forms = named.get("counted") or words.raw("brief.kinds.counted")
    return forms["one" if count == 1 else "many"].format(count=words.number(count), name=named["said"])


# --------------------------------------------------------------------- the zip box, for a zip with no brief

NO_MAP, CALLS_ONLY, NOTHING = "no_map", "calls_only", "nothing"      # why a zip has no brief, by what the city's files hold


def zip_answer(words: Words, why: str, zip_code: str, listed: str | None = None) -> Line:
    """What the front page says under its zip box for a zip with no brief. `zip_code` is what the reader typed, and
    `listed` what stands for the link to the list of every zip: its own words, when nothing else is handed in."""
    return words.line(f"front.zip.{why}", zip=zip_code, list=words.raw("front.zip.list") if listed is None else listed)


# --------------------------------------------------------------------- a shared link's preview card

def calls_line(words: Words, v: rules.Verdict) -> str:
    """A brief's line on the month's calls, as its copy as text gives it: the count, the usual range and the reading."""
    return words.raw("brief.text.calls").format(month=words.month(v.this.month), status=words.raw("ui.brief.status")[v.status], **usual(words, v.this))


def card_reading(words: Words, v: rules.Verdict) -> str:
    """How a card's title says a reading: which side of its usual range the count is on, with the range, "for a second
    month" when the rule flags it, and "too few to judge", with no range, when the rule does not judge it."""
    if v.status == rules.FEW:
        return words.raw("card.reading.few")
    shape = flat(v.this)
    return words.raw(f"card.reading.{shape}.{v.status}" if shape else f"card.reading.{v.status}").format(**usual(words, v.this))


def card_counted(words: Words, count: int, calls: bool = False, kind: str | None = None) -> str:
    """What a card's title counts: offenses reported, a zip's police calls, or one kind of call by the city's name for it."""
    if kind:
        return counted(words, kind, count)
    key = ("call" if count == 1 else "calls") if calls else "none" if count == 0 else "one" if count == 1 else "other"
    return words.raw(f"card.counted.{key}").format(count=words.number(count))


def card_brief(words: Words, zip_code: str, v: rules.Verdict) -> Line:
    """The title of a brief's card: the zip's reported crime that month, in one line."""
    return words.line("card.title.brief", zip=zip_code, month=words.month_year(v.this.month),
                      counted=card_counted(words, v.this.count), reading=card_reading(words, v))


def card_receipt(words: Words, zip_code: str | None, v: rules.Verdict, calls: bool = False, kind: str | None = None) -> Line:
    """The title of a receipt's card: what was flagged, in one line. With no zip it is the whole city's. `kind` is the
    city's name for one kind of call."""
    return words.line("card.title.receipt", who=zip_code or words.raw("card.title.city"), month=words.month_year(v.this.month),
                      counted=card_counted(words, v.this.count, calls, kind), reading=card_reading(words, v))


def card_front(words: Words, month: str, headline: str) -> Line:
    """The title of a front page's card: the month, then the page's own headline. The month opens the title, so
    it takes a capital in a language that writes its months small."""
    return words.line("card.title.front", month=capital(words.month_year(month)), headline=headline)


def card_picture(words: Words) -> str:
    """What the card's picture is, in words: the site's name and its line."""
    site = words.raw("ui.site")
    return words.raw("card.picture").format(name=site["name"], tagline=site["tagline"])


def ranking(words: Words, city: bool = False) -> str:
    """The line that closes a card's description, and a receipt's "Keep in mind" in its copy as text: this is not a ranking."""
    return words.raw("receipt.city.text.ranking" if city else "receipt.text.ranking")


def direction(v: rules.Verdict) -> str | None:
    """Against the same month a year earlier: "up", "down", "level", or None with nothing to compare."""
    if not v.year_ago:
        return None
    if percent(v.this.count, v.year_ago) == 0:
        return "level"
    return "up" if v.this.count > v.year_ago else "down"


def change(words: Words, v: rules.Verdict) -> str | None:
    """ "down 9% from last October", or None when that month had none.

    From under 30 that month the count is given in place of a percent: "up from 25 last October".
    """
    way = direction(v)
    if way is None:
        return None
    if way != "level" and not in_percent(v.year_ago):
        return words.raw(f"change.from.{way}").format(count=words.number(v.year_ago), month=words.month(v.this.month))
    return words.raw(f"change.{way}").format(percent=percent(v.this.count, v.year_ago), month=words.month(v.this.month))


def city_change(words: Words, v: rules.Verdict, city: rules.Verdict | None) -> str:
    """What follows a zip's change to set it beside the city's: ", against 5% citywide".

    Nothing where the zip's change is not a percent: the two are compared only by how much each changed.
    """
    if city is None or direction(city) is None or not in_percent(v.year_ago):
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
    """The one sentence that says the flagged zips moved with the city. None when there is nothing to say. Exactly
    one of several has a form of its own: "one of the three was", where two of the three "were"."""
    if not (ed.city_outside and ed.flagged):
        return None
    side = "low" if ed.city.this.side == rules.BELOW else "high"
    flagged, moved = len(ed.flagged), len(ed.flagged_with_city)
    key = "none" if moved == 0 else ("one_of" if moved == 1 else "some") if moved < flagged else "one" if flagged == 1 else "both" if flagged == 2 else "all"
    return words.line(f"front.with_city.{side}.{key}", flagged=words.count(flagged), With=capital(words.count(moved)))


def flagged_row(words: Words, v: rules.Verdict) -> Line:
    return words.line(f"front.row.flagged.{v.status}", last_month=words.month(v.last.month), **usual(words, v.this))


def no_longer_row(words: Words, v: rules.Verdict, was: str) -> Line:
    return words.line(f"front.row.no_longer.{was}.{v.status}", last_month=words.month(v.last.month),
                      month=words.month(v.this.month), **usual(words, v.this))


def inside_row(words: Words, v: rules.Verdict) -> Line:
    """A zip inside its usual range, on the list of every zip."""
    return words.line("front.row.inside.range", **usual(words, v.this))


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


def today(words: Words, pulled: str) -> Line:
    """The line under whatever opens the city's records. The city shows them as they are that day, and a page counts
    them as they were on the day of its pull, so a reader can meet two counts. It says no more than that: not which
    count is right, and not why the city changed a record."""
    return words.line("dates.today", pulled=words.day(pulled))


# --------------------------------------------------------------------- the corrections log

def correction(words: Words, e) -> dict:
    """The lines of one entry of the corrections log, from a monthly pull's revision note (`corrections.Entry`): its
    headline, the sentence under it, what the other counts are counts of, how many verdicts changed, and the label of
    the link to the full list. A figure is one zip's count for one month, of offenses reported or of calls."""
    pull = words.month(e.day[:7])
    year = e.day[:4]
    # A month is named alone when every month is in the pull's own year, as on the mockup; otherwise with its year.
    named = (lambda m: words.month(m)) if all(m[:4] == year for m in e.months) else words.month_year
    n = e.figures
    if n == 0:
        text = words.line("corrections.city.text_none", pull=pull)
    elif len(e.months) > 3:
        text = words.line("corrections.city.text_span", pull=pull, count=words.number(n), n=words.count(len(e.months)),
                          first=words.month_year(e.months[0]), last=words.month_year(e.months[-1]))
    else:
        text = words.line("corrections.city.text_one" if n == 1 else "corrections.city.text", pull=pull, count=words.number(n),
                          months=words.listed([named(m) for m in e.months]))
    tables = words.raw("ui.corrections.entry.tables")
    table = lambda name: tables[name.removesuffix(".csv").replace("-", "_")]
    said = {
        "headline": words.line("corrections.city.headline_none" if n == 0 else "corrections.city.headline_one" if n == 1 else "corrections.city.headline",
                               count=words.number(n)),
        "text": text,
    }
    if e.others:
        said["others"] = words.line("corrections.city.others", tables=capital(words.listed([table(name) for name, _ in e.others])))
    if e.verdicts:
        said["verdicts"] = words.line("corrections.city.verdicts_one" if len(e.verdicts) == 1 else "corrections.city.verdicts",
                                      count=capital(words.count(len(e.verdicts))))
    if e.data and e.total:
        said["data"] = words.line("corrections.city.data_one" if e.total == 1 else "corrections.city.data", count=words.number(e.total))
    return said


def moved_verdict(words: Words, v) -> Line:
    """Which verdict an entry's line is about (`corrections.Moved`): the measure by the name the site gives it, and the
    edition. "Reported crime, August 2026", and for a type of offense or a kind of call its plain name."""
    section = words.raw("ui.brief")
    measure = {corrections.CRIME: section["crime"]["heading"], corrections.CALLED: section["calls"]["heading"]}.get(v.measure) \
        or (words.offense(v.name) if v.measure == corrections.TYPE else words.call(v.name))["label"]
    return words.line("corrections.city.verdict", measure=measure, month=words.month_year(v.month))


# --------------------------------------------------------------------- receipt

def gap(v: rules.Verdict, side: str) -> Fraction:
    """How far this month's count sits from the 12-month average, toward the flag's side, in records."""
    away = v.average_per_day * months.days_in(v.this.month) - v.this.count
    return away if side == rules.LOW else -away


def most_of(v: rules.Verdict, listed: list, unlisted: list):
    """Which part of a flagged count may be said to hold most of its change: `listed` and `unlisted` are the verdicts
    of the parts a receipt lists and of those it leaves out as too few to judge.

    A part holds most when its own gap from its 12-month average is more than half of the whole count's. It gives the
    listed part that holds most, or None when no part does, listed or not. When the part furthest out is one the
    receipt does not list, and it holds most, it gives NOT_SAID: the receipt can neither name a part the rule cannot
    judge nor say that no part holds most, so it says neither.
    """
    side, whole = v.status, gap(v, v.status)
    furthest = max(listed + unlisted, key=lambda part: gap(part, side), default=None)
    if furthest is None or not 2 * gap(furthest, side) > whole > 0:
        return None
    return furthest if any(furthest is part for part in listed) else NOT_SAID


NOT_SAID = object()     # most_of: a part the receipt does not list holds most of the change


def extreme(v: rules.Verdict, series: dict, first: str) -> bool:
    """Whether last month and this month are the two lowest (or highest) on record, counted per day."""
    per_day = lambda m: Fraction(int(series.get(m, 0)), months.days_in(m))
    pair = [per_day(v.last.month), per_day(v.this.month)]
    rest = [per_day(m) for m in months.span(first, months.shift(v.this.month, -2))]
    if not rest:
        return False
    return max(pair) < min(rest) if v.status == rules.LOW else min(pair) > max(rest)


def drove(words: Words, v: rules.Verdict, types: list) -> list:
    """ "What drove it": `types` is a list of (the city's name for a type of offense, its Verdict) for one zip and month."""
    side = v.status
    away, toward = (rules.ABOVE, rules.HIGH), (rules.BELOW, rules.LOW)
    if side == rules.HIGH:
        away, toward = toward, away
    judged = sorted(((name, t) for name, t in types if t.judged), key=lambda pair: (-gap(pair[1], side), pair[0]))
    if not judged:
        return [words.line("receipt.types.none")]
    said = lambda names: capital(words.listed(words.named(name) for name in names))
    month, last_month = words.month(v.this.month), words.month(v.last.month)
    most = most_of(v, [t for _, t in judged], [t for _, t in types if not t.judged])
    lines = [] if most is NOT_SAID else [words.line(f"receipt.types.most.{side}_none")] if most is None else \
            [words.line(f"receipt.types.most.{side}", type=words.named(next(name for name, t in judged if t is most)))]
    # One type takes "was" and "its". Two or more take "were" and "their", and so does one whose name is a plural.
    single = lambda names: len(names) == 1 and not words.offense(names[0]).get("plural")
    outside = [name for name, t in judged if t.status in toward]
    if outside:
        lines.append(words.line(f"receipt.types.outside.{side}.{'one' if single(outside) else 'other'}", Types=said(outside), month=month))
        before = [name for name, t in judged if t.status in toward and t.last.side == toward[0]]
        if before:
            key = (("it" if single(outside) else "they") if len(outside) == 1 else "both" if len(outside) == 2 else "all") if len(before) == len(outside) else \
                  ("one" if single(before) else "other")
            lines.append(words.line(f"receipt.types.before.{side}.{key}", Types=said(before), count=words.count(len(before)), last_month=last_month))
    against = [name for name, t in judged if t.status in away]
    if against:
        lines.append(words.line(f"receipt.types.against.{side}.{'one' if single(against) else 'other'}", Types=said(against), month=month))
    return lines


def receipt(words: Words, zip_code: str, v: rules.Verdict, series: dict, first: str, types: list, reports: int | None, pulled: str) -> dict:
    """Every filled sentence on the receipt of a flagged zip. `series` is the zip's monthly counts, `first` the first month on record."""
    side = v.status
    month, last_month = words.month(v.this.month), words.month(v.last.month)
    span = [m for m, _ in v.baseline]
    judged = sorted(((name, t) for name, t in types if t.judged), key=lambda pair: (-gap(pair[1], side), pair[0]))
    low, high = rate(v.low_per_day), rate(v.high_per_day)
    counted = [words.line("receipt.counted.what", zip=zip_code, days=words.days(v.last.month, v.this.month)), words.line("receipt.counted.per_day")]
    if reports:
        counted.append(words.line("receipt.counted.reports", month=month, count=words.number(v.this.count), reports=words.number(reports)))
    last_day = f"{v.this.month}-{months.days_in(v.this.month):02d}"
    mind = [words.line(f"receipt.mind.{side}")]
    if zip_code in words.raw("places"):
        mind.append(words.line(f"places.{zip_code}"))
    mind.append(words.line("receipt.mind.changes"))
    return {
        "headline": words.line("receipt.headline.flagged", zip=zip_code, month=month, **usual(words, v.this)),
        "last": words.line(f"receipt.last.{side}", last_month=last_month, **usual(words, v.last)),
        "chart_alt": words.line("receipt.chart.alt", zip=zip_code, first=words.month_year(span[0]), last=words.month_year(v.this.month),
                                low=low, high=high, last_month=words.month_year(v.last.month), last_rate=rate(v.last.per_day),
                                month=words.month_year(v.this.month), rate=rate(v.this.per_day)),
        "chart_caption": words.line("receipt.chart.caption", low=low, high=high, last_month=last_month, month=month),
        "table": words.line("receipt.chart.table", first=words.month_year(span[0]), last=words.month_year(span[-1])),
        "why": words.line(f"receipt.why.{side}", last_month=last_month, month=month, average=rate(v.average_per_day)),
        "extreme": words.line(f"receipt.why.{'lowest' if side == rules.LOW else 'highest'}", first=words.month_year(first))
                   if extreme(v, series, first) else None,
        "small": words.line(f"receipt.why.small.{side}") if v.small else None,
        "types_label": words.line("receipt.types.label", month=month),
        "types": [{"name": words.offense(name)["label"], "usual": usual_said(words, t.this),
                   "count": words.number(t.this.count)} for name, t in judged],
        "judged": judged,       # the same types in the same order, each by the city's name with its verdict: for the data file
        "listed": words.line("receipt.types.listed") if judged else None,
        "drove": drove(words, v, types),
        "counted": counted,
        "source": words.line("receipt.source.credit", records=dates(words, last_day, pulled)[0].text),
        "today": today(words, pulled),
        "open": words.line("receipt.source.open", count=words.number(v.last.count + v.this.count)),
        "mind": mind,
        "computed": words.line("receipt.foot.computed", pulled=words.day(pulled)),
    }


def receipt_city(words: Words, v: rules.Verdict, series: dict, first: str, types: list, pulled: str) -> dict:
    """Every filled sentence on the receipt for the whole city's reported crime, when the rule flags its total. The
    front page says the city's reading once, and that sentence opens this receipt. It is a zip's receipt but for the
    lines that name the place: the claim, what is read aloud for the chart, the two months' place in the record, and
    what was counted. `series` is the city's monthly counts and `types` its offenses by type as the rule judges them.
    It has no line on how many reports the offenses came from: the tables count reports zip by zip, and those do not
    add up to the city's."""
    if v.small or not any(t.judged for _, t in types):
        raise ValueError("the whole city averages under 30 offenses a month, or none of its types can be judged: its receipt has no words for that")
    side, month, last_month = v.status, words.month(v.this.month), words.month(v.last.month)
    span = [m for m, _ in v.baseline]
    said = receipt(words, "", v, series, first, types, None, pulled)      # a zip's, with no zip: the lines below take its place
    return {
        **said,
        "headline": words.line("receipt.city.headline", month=month, **usual(words, v.this)),
        "chart_alt": words.line("receipt.city.chart_alt", first=words.month_year(span[0]), last=words.month_year(v.this.month),
                                low=rate(v.low_per_day), high=rate(v.high_per_day), last_month=words.month_year(v.last.month),
                                last_rate=rate(v.last.per_day), month=words.month_year(v.this.month), rate=rate(v.this.per_day)),
        "extreme": words.line(f"receipt.city.why.{'lowest' if side == rules.LOW else 'highest'}", first=words.month_year(first))
                   if extreme(v, series, first) else None,
        "counted": [words.line("receipt.city.counted", days=words.days(v.last.month, v.this.month)), *said["counted"][1:]],
    }


def receipt_calls(words: Words, zip_code: str, v: rules.Verdict, series: dict, first: str, listed, pulled: str) -> dict:
    """Every filled sentence on the receipt for a zip's calls, when the rule flags them. It has the lines the receipt
    for reported crime has, under the same names, so one page draws both. `series` is the zip's calls month by month,
    `first` the first month on record, and `listed` the brief's own judging of every kind of call (`kinds.Kinds`).

    "What drove it" lists the kinds that got a verdict: those people start, then those police start, apart, as the
    brief lists them. Within each, the kind that makes up most of the drop, or rise, comes first. Which kinds were
    outside their usual range is said in the brief's own sentence (`outside`). That sentence is drawn from the kinds
    people start, so the page sets it under their list and above the kinds police start, which it does not count.

    Whether one kind holds most of the change is worked out over every kind, the ones too few to judge included
    (`most_of`): when one of those holds most, the receipt says neither that a kind does nor that none does."""
    side = v.status
    month, last_month = words.month(v.this.month), words.month(v.last.month)
    span = [m for m, _ in v.baseline]
    low, high = rate(v.low_per_day), rate(v.high_per_day)
    by_gap = lambda part: sorted(part, key=lambda kind: (-gap(kind.verdict, side), kind.name))
    people, officers = by_gap(listed.judged), by_gap(listed.officers)
    row = lambda kind: {"name": words.call(kind.name)["label"], "usual": usual_said(words, kind.verdict.this), "count": words.number(kind.verdict.this.count)}
    drove = []
    if people or officers:
        most = most_of(v, [kind.verdict for kind in people + officers], [kind.verdict for kind in listed.few])
        if most is None:
            drove.append(words.line(f"receipt.calls.kinds.most.{side}_none"))
        elif most is not NOT_SAID:
            top = next(kind for kind in people + officers if kind.verdict is most)
            drove.append(words.line(f"receipt.calls.kinds.most.{side}", kind=words.call(top.name)["said"]))
            if top in officers:
                drove.append(words.line("receipt.calls.kinds.most.officers"))
    else:
        drove.append(words.line("receipt.calls.kinds.none"))
    last_day = f"{v.this.month}-{months.days_in(v.this.month):02d}"
    mind = [words.line(f"receipt.calls.mind.{side}")]
    if zip_code in words.raw("places"):
        mind.append(words.line(f"places.{zip_code}"))
    mind.append(words.line("receipt.mind.changes"))
    return {
        "headline": words.line("receipt.calls.headline.flagged", zip=zip_code, month=month, **usual(words, v.this)),
        "last": words.line(f"receipt.last.{side}", last_month=last_month, **usual(words, v.last)),
        "chart_alt": words.line("receipt.calls.chart.alt", zip=zip_code, first=words.month_year(span[0]), last=words.month_year(v.this.month),
                                low=low, high=high, last_month=words.month_year(v.last.month), last_rate=rate(v.last.per_day),
                                month=words.month_year(v.this.month), rate=rate(v.this.per_day)),
        "chart_caption": words.line("receipt.calls.chart.caption", low=low, high=high, last_month=last_month, month=month),
        "table": words.line("receipt.calls.chart.table", first=words.month_year(span[0]), last=words.month_year(span[-1])),
        "why": words.line(f"receipt.why.{side}", last_month=last_month, month=month, average=rate(v.average_per_day)),
        "extreme": words.line(f"receipt.why.{'lowest' if side == rules.LOW else 'highest'}", first=words.month_year(first))
                   if extreme(v, series, first) else None,
        "small": words.line(f"receipt.calls.small.{side}") if v.small else None,
        "types_label": words.line("receipt.calls.kinds.label", month=month),
        "types": [row(kind) for kind in people], "officers": [row(kind) for kind in officers],
        # The same kinds in the same order, each by the city's name with its verdict: for the data file.
        "judged": [(kind.name, kind.verdict) for kind in people], "judged_officers": [(kind.name, kind.verdict) for kind in officers],
        "outside": kinds(words, [(kind.name, kind.verdict) for kind in listed.judged]) if people else None,
        "listed": words.line("receipt.calls.kinds.listed") if people or officers else None,
        "drove": drove,
        "counted": [words.line("receipt.calls.counted.what", zip=zip_code, days=words.days(v.last.month, v.this.month)), words.line("receipt.counted.per_day"),
                    words.line("receipt.calls.counted.officers")],
        "source": words.line("receipt.calls.source.credit", records=dates(words, last_day, pulled)[0].text),
        "today": today(words, pulled),
        "open": words.line("receipt.source.open", count=words.number(v.last.count + v.this.count)),
        "mind": mind,
        "computed": words.line("receipt.foot.computed", pulled=words.day(pulled)),
    }


def places_for(v: rules.Verdict) -> int:
    """How many decimals a receipt's per-day figures take for one kind of call: one, as on every receipt, or more where
    one would blur what the receipt shows. A kind can run to a handful of calls a month, a tenth of a call a day.

    It takes the fewest, up to three, at which each of the two months reads apart from the edge of the usual range it
    is past, the range's two edges read apart, and neither edge nor the average reads as nothing when it is something."""
    edge = v.low_per_day if v.status == rules.LOW else v.high_per_day
    for places in (1, 2):
        said = lambda value: rate(value, places)
        apart = all(said(r.per_day) != said(edge) for r in (v.this, v.last)) and (v.low_per_day == v.high_per_day or said(v.low_per_day) != said(v.high_per_day))
        if apart and all(not value or said(value) != said(0) for value in (v.low_per_day, v.high_per_day, v.average_per_day)):
            return places
    return 3


def receipt_kind(words: Words, zip_code: str, city_name: str, v: rules.Verdict, series: dict, first: str, by_officers: bool, pulled: str) -> dict:
    """Every filled sentence on the receipt for one kind of call in a zip, when the rule flags it. It has the lines the
    receipt for a zip's calls has, under the same names, but for "What drove it": a kind has no parts to list.

    `city_name` is the city's own name for the kind, `series` the zip's calls of that kind month by month, `first` the
    first month on record, and `by_officers` whether police mostly start the kind themselves. The per-day figures take
    as many decimals as `places_for` says, and the receipt gives that number as `places` for the page's own figures."""
    side, places = v.status, places_for(v)
    said = lambda value: rate(value, places)
    month, last_month = words.month(v.this.month), words.month(v.last.month)
    span = [m for m, _ in v.baseline]
    low, high = said(v.low_per_day), said(v.high_per_day)
    none = not v.high_per_day       # not one call in the 12 months of the usual range
    headline = words.line(f"receipt.kind.headline.{flat(v.this) or 'range'}", zip=zip_code, month=month, counted=counted(words, city_name, v.this.count),
                          low=words.number(v.this.usual_low), high=words.number(v.this.usual_high))
    last = words.line(f"receipt.kind.last.{side}.{flat(v.last)}" if flat(v.last) else f"receipt.last.{side}", last_month=last_month, **usual(words, v.last))
    charted = dict(zip=zip_code, first=words.month_year(span[0]), last=words.month_year(v.this.month), low=low, high=high,
                   last_month=words.month_year(v.last.month), last_rate=said(v.last.per_day), month=words.month_year(v.this.month), rate=said(v.this.per_day))
    began = min((m for m, n in series.items() if int(n)), default=None)
    last_day = f"{v.this.month}-{months.days_in(v.this.month):02d}"
    mind = [words.line(f"receipt.kind.mind.officers.{side}")] if by_officers else [words.line("receipt.kind.mind.call"), words.line(f"receipt.kind.mind.{side}")]
    if zip_code in words.raw("places"):
        mind.append(words.line(f"places.{zip_code}"))
    mind.append(words.line("receipt.mind.changes"))
    return {
        "places": places,
        "headline": headline, "last": last,
        "chart_alt": words.line("receipt.kind.chart.alt_none" if none else "receipt.kind.chart.alt", **charted),
        "chart_caption": words.line("receipt.kind.chart.caption_none", last_month=last_month, month=month) if none else
                         words.line("receipt.calls.chart.caption", low=low, high=high, last_month=last_month, month=month),
        "table": words.line("receipt.calls.chart.table", first=words.month_year(span[0]), last=words.month_year(span[-1])),
        "why": words.line(f"receipt.why.{side}", last_month=last_month, month=month, average=said(v.average_per_day)),
        "extreme": words.line(f"receipt.kind.why.{'lowest' if side == rules.LOW else 'highest'}", first=words.month_year(first))
                   if extreme(v, series, first) else None,
        # The zip's first call of the kind falls inside the 14 months the receipt shows: part of the usual range is from
        # before the zip had any. Said, because a kind the city has only lately begun to use reads as a rise.
        "began": words.line("receipt.kind.why.first", month=words.month_year(began)) if began and span[0] <= began and began > first else None,
        "small": words.line(f"receipt.kind.why.small.{side}") if v.small else None,
        "counted": [words.line("receipt.kind.counted.what", city=city_name, zip=zip_code, days=words.days(v.last.month, v.this.month)), words.line("receipt.counted.per_day")]
                   + ([words.line("receipt.kind.counted.officers")] if by_officers else []),
        "source": words.line("receipt.calls.source.credit", records=dates(words, last_day, pulled)[0].text),
        "today": today(words, pulled),
        "open": words.line("receipt.source.open", count=words.number(v.last.count + v.this.count)),
        "mind": mind,
        "computed": words.line("receipt.foot.computed", pulled=words.day(pulled)),
    }


def look_further(words: Words, zip_code: str, areas: list, page: str) -> dict:
    """The words of the "Look further" block. `areas` is the one or two patrol areas the zip's row names; `page` is "receipt" or "brief"."""
    names = [words.raw("areas.names").get(area, area.title()) for area in areas]
    if not names:
        who = words.line("look.who.none")
    elif len(names) == 1:
        who = words.line("look.who.one", zip=zip_code, a=names[0])
    else:
        who = words.line("look.who.two", zip=zip_code, a=names[0], b=names[1])
    return {"lead": words.line(f"look.lead.{page}"), "who": who, "copy": words.line(f"look.copy.{page}"),
            "saffe": [(area, words.raw("look.who.saffe").format(a=name)) for area, name in zip(areas, names)]}


MAIL = ("zip", "month", "claim", "page", "ask")     # the lines of the letter a report starts, in order


def report_mail(words: Words, zip_code: str | None, month: str, claim: str, address: str) -> list:
    """The letter a receipt's "Report a problem" link starts: its subject, then its lines. `claim` is the receipt's
    headline. With no zip it is the letter for the whole city's receipt, whose subject and first line say so."""
    told = {"zip": zip_code, "month": words.month_year(month), "claim": claim, "address": address}
    city = words.raw("receipt.city.report_mail") if zip_code is None else {}
    return [words.line(f"receipt.city.report_mail.{key}" if key in city else f"receipt.report_mail.{key}", **told) for key in ("subject", *MAIL)]


def postmark_letters(words: Words, month: str) -> str:
    """What the dated postmark draws over the year: the month's short name, in capitals. "OCT" for October in both
    languages, "AUG" for August and "AGO" for agosto. The picture is drawn from this (scripts/mkmark.py), so it says the
    month as an axis of the site's own charts does, and takes no word of its own."""
    return words.raw("months.short.names")[months.split(month)[1] - 1].upper()


def postmark_label(words: Words, month: str) -> str:
    """The dated postmark, said in place of the picture: "Postmark: San Antonio, Texas, October 2026"."""
    return words.raw("ui.site.postmark").format(month=words.month(month), year=months.split(month)[0])


def translated(words: Words) -> str | None:
    """What a page of a translated site says of itself: that it is a translation from English and may have mistakes,
    and which page to go by. English is the original, and an English page says none of it."""
    return None if words.language == "en" else words.raw("ui.translation.line")


def translation_mail(words: Words, address: str) -> list:
    """The letter a translated page's "Report a problem with the translation" link starts: its subject, then its
    lines. It names the page a reader is on and asks what looks wrong, as a receipt's letter does."""
    mail = words.raw("ui.translation.mail")
    return [mail["subject"], mail["page"].format(address=address), mail["ask"]]


def copy_translated(words: Words, english: str) -> list:
    """The lines a translated page's copy as text carries for it: the line, then the same page on the English site,
    as a copy gives each link, its words and its address in full. A copy has no top strip to find it in."""
    line = translated(words)
    return [] if line is None else [line, words.raw("ui.copy.link").format(label=words.raw("ui.site.other_language"), address=english)]


def cite(words: Words, page: str, address: str, month: str, zip_code: str | None = None, kind: str | None = None) -> str:
    """The line that says how to cite a page, in its data file and in its copy as text. `page` names the line under
    `data.cite`: "brief", "front", "zips", "methods", or "receipt.zip" for a receipt of a zip's reported crime. `month`
    is the page's month, or for a page that is the site's and not a month's, the newest edition."""
    return words.raw(f"data.cite.{page}").format(zip=zip_code, month=words.month_year(month), address=address, kind=kind)


def receipt_place(zip_code: str | None, calls: bool = False, kind: str | None = None) -> str:
    """Which of the four receipts one is, as its cite line is named: the whole city's, one kind of call's, a zip's
    calls' or a zip's reported crime's."""
    return "city" if zip_code is None else "kind" if kind else "calls" if calls else "zip"


def cited(words: Words, line: str) -> str:
    """A cite line as a copy as text carries it, under its label."""
    return words.raw("ui.copy.cite").format(cite=line)


def receipt_words(words: Words, zip_code: str | None, calls: bool = False, kind: str | None = None) -> dict:
    """The fixed words of a receipt's two copies, its copy as text and its data file: the receipt's for reported crime,
    with the lines worded for calls, for one kind of call, and for the whole city, which has no zip, laid over them."""
    t = words.raw("receipt.text")
    if calls or kind:
        t = {**t, **words.raw("receipt.calls.text")}
    if kind:
        t = {**t, **words.raw("receipt.kind.text")}
    if zip_code is None:
        t = {**t, **words.raw("receipt.city.text")}
    return t


def receipt_text(words: Words, zip_code: str | None, v: rules.Verdict, said: dict, address: str, calls: bool = False, kind: str | None = None,
                 english: str | None = None, lifeline: str | None = None) -> str:
    """The receipt as plain text: what its copy button copies, and the file beside the page. With `calls` it is the
    receipt for a zip's calls, which words four of its lines for calls and lists the kinds police start apart. With
    `kind`, the site's name for one kind of call, it is that kind's receipt: the one for calls, with its own first line
    and rule, no list, and its per-day figures to the decimals the receipt says (`said["places"]`). With no zip it is
    the whole city's: its own first line and rule, and its own word on rankings."""
    t = receipt_words(words, zip_code, calls, kind)
    places = said.get("places", 1)
    months_line = t["months"].format(items=words.raw("lists.comma").join(
        t["month"].format(month=words.month_year(m, short=True), rate=rate(Fraction(n, months.days_in(m)), places)) for m, n in v.baseline))
    lines = [t["title"].format(zip=zip_code, month=words.month_year(v.this.month), kind=kind), "",
             t["status"].format(status=words.raw("ui.receipt")[v.status]) + " " + said["headline"].text + " " + said["last"].text,
             " ".join(line.text for line in (said["why"], said["extreme"], said.get("began"), said["small"]) if line), months_line]
    if said.get("types"):
        lines.append(" ".join([t["types"].format(month=words.month(v.this.month), items="; ".join(
            t["type"].format(name=row["name"], count=row["count"], usual=row["usual"]) for row in said["types"]))]
            + ([said["outside"].text] if said.get("outside") else [])))
    if said.get("officers"):
        lines.append(t["officers"].format(items="; ".join(
            t["type"].format(name=row["name"], count=row["count"], usual=row["usual"]) for row in said["officers"])) + " " + words.raw("ui.brief.kinds.officers_note"))
    if said.get("drove"):
        lines.append(" ".join(line.text for line in said["drove"]))
    if lifeline:        # the page gives a count of suicide calls: where to call, under the counts as on the page
        lines.append(lifeline)
    lines += ["", " ".join(line.text for line in said["counted"]), t["rule"],
              t["mind"].format(lines=" ".join(line.text for line in said["mind"])) + " " + t["ranking"],
              said["source"].text + " " + said["today"].text, *copy_translated(words, english), "",
              cited(words, cite(words, f"receipt.{receipt_place(zip_code, calls, kind)}", address, v.this.month, zip_code, kind)),
              t["address"].format(address=address)]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- methods

def methods_example(words: Words, example) -> dict:
    """One worked example on the methods page: the labels on its bar and the paragraph under it. `example` is a methods.Example.

    The paragraph is written for a flagged zip, unusually low or unusually high, and for a zip a single month outside
    its range and past its flag line, below or above. Nothing else is an example, and wording is the owner's to write.
    """
    v = example.verdict
    short = words.raw("months.short.names")
    name = lambda month: short[months.split(month)[1] - 1]
    said = lambda value: rate(value, example.places)       # one decimal, or more where two figures would read alike
    this, last = said(example.per_day(v.this)), said(example.per_day(v.last))
    fields = {"low": said(v.low_per_day), "high": said(v.high_per_day), "average": said(v.average_per_day), "line": said(example.line_per_day),
              "this": this, "last": last, "month": words.month(v.this.month), "last_month": words.month(v.last.month)}
    if v.flagged:
        key = v.status      # unusually low or unusually high: both months past the line
    elif example.one_month_out:
        key = v.status      # below or above its range and past the flag line this month, and inside the range last month
    else:
        raise ValueError(f"the methods page has no wording for an example that is {v.status} after a month {v.last.side} its range")
    return {"line": words.line("methods.example.line", line=fields["line"]), "usual": words.line("methods.example.usual", low=fields["low"], high=fields["high"]),
            "both": words.line("methods.example.both", last_month=name(v.last.month), last=last, month=name(v.this.month), this=this),
            "this": words.line("methods.example.one", month=name(v.this.month), rate=this), "last": words.line("methods.example.one", month=name(v.last.month), rate=last),
            "said": words.line(f"methods.example.{key}", **fields)}


# The questions the questions page asks, in order. Each has its words under ui.questions; a new one is added here.
QUESTIONS = ("official", "source", "updated", "range", "few", "ranking", "check", "more")


def questions(words: Words, f) -> dict:
    """The questions page's lines that carry a figure or a zip. `f` is a questions.Facts: each comes from the tables.
    An example link is left out when the month has no such zip."""
    if f.without < 2:   # "except 1 that have no area": the answer is worded for several, and for none it would say another thing
        raise ValueError(f"the questions page has no wording for {f.without} zips with offenses on file and no brief")
    said = {"range": words.line("questions.range", zips=words.spelled(f.by_chance)),
            "few": words.line("questions.few", without=f.without, minimum=f.minimum, first=f.named[0], second=f.named[1])}
    if f.few:
        said["few_link"] = words.line("questions.few_link", zip=f.few)
    if f.receipt:
        said["check_link"] = words.line("questions.check_link", zip=f.receipt)
    return said


def methods(words: Words, f) -> dict:
    """The methods page's lines that carry a figure. `f` is a methods.Facts: every figure here comes from the tables."""
    first = words.month_year(f.first)
    whole = lambda value: int(value + Fraction(1, 2))
    between = f.months_a_flag
    if between < 2:     # "about one zip every one months": with this many zips judged the sentence needs other words
        raise ValueError(f"the methods page has no wording for a flag by chance every {between} month among {f.judged} zips")
    return {
        "offenses": words.line("methods.data.offenses", offenses=words.number(f.offenses), first=first),
        "calls": words.line("methods.data.calls", calls=f"{f.calls / 1_000_000:.2f}", first=first),
        "zip": words.line("methods.counted.zip", no_zip=whole(f.no_zip * 100)),
        "outside": words.line("methods.judged.outside", by_chance=f.by_chance, judged=f.judged),
        "why": words.line("methods.judged.why", months=words.spelled(between)),
        "few": words.line("methods.judged.few", minimum=rules.MINIMUM, chance=words.number(rules.CHANCE.denominator)),
        "percent": words.line("methods.judged.percent", line=PERCENT_FROM),
        "front": words.line("methods.judged.front", judged=f.judged, callouts=words.count(CALLOUTS)),
        "dates": words.line("methods.judged.dates", first=first, first_judged=words.month_year(f.first_judged)),
        "left": words.line("methods.waits.left", no_arrival=whole(1 / f.no_arrival), by_officer=whole(f.by_officer * 10),
                           needed=waits_module.ENOUGH, hourly=waits_module.ENOUGH_IN_AN_HOUR),
        "rows": words.line("methods.outcomes.rows", least=outcomes_module.ENOUGH),
        "cities": words.line("methods.notcovered.cities", Count=capital(words.spelled(len(f.cities)))),
        "names": words.line("methods.notcovered.names", names=words.listed(f.cities)),
        "zips": words.line("methods.notcovered.zips", judged=f.judged, partly=f.partly),
        # The heading over the worked examples says how many the month has. A month with none has no heading.
        **({"examples": words.line(f"methods.judged.{'examples' if len(f.examples) == 2 else 'one_example'}", month=words.month(f.month))} if f.examples else {}),
    }


# ----------------------------------------------------------------------- brief

def measure(words: Words, name: str, v: rules.Verdict, city: rules.Verdict | None = None, after: Line | None = None) -> Line:
    """Sentence 1 or 2 of a brief: `name` is "crime" or "calls".

    `after` is the sentence this one follows. One month outside the range, or two without the margin, ends on a line
    about what counts as unusual. Where the sentence before has just ended on the same line, this one says "as
    well" and does not say it over.
    """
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
    if after is not None and key.split("_")[0] in (rules.ABOVE, rules.BELOW):
        before = after.key.rsplit(".", 1)[1]
        if before == key:
            key += "_too"       # the same finding, and so the same closing line
        elif key.endswith("_again") and before.endswith("_again"):
            key += "_same"      # the other side of the range, and the same closing line
    return words.line(f"brief.{name}.{key}", **fields)


def kinds(words: Words, verdicts: list) -> Line:
    """Sentence 3: `verdicts` is a list of (the city's name for a kind of call, Verdict), one per kind.

    It names three kinds at most. A kind that is unusually high or low is named before one that is a single month
    outside its range, however far that one moved (kinds.called_out). When more than three are outside and some are
    unusually high or low, those get a clause of their own, and the furthest out of the rest follow.
    """
    judged = [(name, v) for name, v in verdicts if v.judged]
    out = sorted(((name, v) for name, v in judged if v.status in OUTSIDE), key=lambda pair: called_out(pair[1]))
    if not judged:
        return words.line("brief.kinds.none")
    if not out:
        key = "inside_one" if len(judged) == 1 else "inside_both" if len(judged) == 2 else "inside_all"
        return words.line(f"brief.kinds.{key}", judged=words.count(len(judged)))

    def item(name: str, v: rules.Verdict, told: bool = False) -> str:
        """One kind in the sentence. `told` when the words before it have said it is unusually high or low."""
        key = ".".join(part for part in ("told" if told else None, flat(v.this), v.status) if part)
        return words.raw(f"brief.kinds.item.{key}").format(counted=counted(words, name, v.this.count), **usual(words, v.this))

    def listed(items: list) -> str:
        if len(items) == 2:
            return words.raw("lists.two").format(a=items[0], b=items[1])
        if len(items) == 3:
            return words.raw("lists.three").format(a=items[0], b=items[1], c=items[2])
        return items[0]

    said = {"Outside": capital(words.count(len(out)))}
    flagged = [(name, v) for name, v in out if v.flagged]
    if len(out) <= CALLOUTS or not flagged:
        # Every one is named, or none is unusually high or low: one list, in order.
        key = "out_one" if len(out) == 1 else "out_some" if len(out) <= CALLOUTS else "out_many"
        return words.line(f"brief.kinds.{key}", items=listed([item(name, v) for name, v in out[:CALLOUTS]]), **said)
    sides = {v.status for _, v in flagged}
    side = "mixed" if len(sides) == 2 else "high" if sides == {rules.HIGH} else "low"
    size = "more" if len(flagged) > CALLOUTS else "one" if len(flagged) == 1 else "many"
    first = words.raw(f"brief.kinds.flagged.{size}_{side}").format(
        Flagged=capital(words.count(len(flagged))), items=listed([item(name, v, told=side != "mixed") for name, v in flagged[:CALLOUTS]]))
    rest = [(name, v) for name, v in out if not v.flagged][:CALLOUTS - len(flagged[:CALLOUTS])]
    if not rest:
        return words.line("brief.kinds.out_flagged", flagged=first, **said)
    then = words.raw(f"brief.kinds.rest.{'one' if len(rest) == 1 else 'two'}").format(items=listed([item(name, v) for name, v in rest]))
    return words.line("brief.kinds.out_flagged_rest", flagged=first, rest=then, **said)


def wait(words: Words, median_seconds: int | None, slowest_seconds: int | None) -> Line:
    """Sentence 4: the median non-emergency wait and the 90th percentile, in seconds. None when too few are timed."""
    if median_seconds is None:
        return words.line("brief.wait.few")
    return words.line("brief.wait.typical", median=minutes(median_seconds), slowest=minutes(slowest_seconds))


def outcome(words: Words, endings: dict) -> Line:
    """Sentence 5: `endings` counts calls by how they ended: "no_report", "report" and "cancelled".

    A count under any other name is one of the city's few other outcomes. It is in the total and is never the one named.
    """
    total = sum(endings.values())
    most = max(("no_report", "report", "cancelled"), key=lambda how: endings.get(how, 0))
    share = words.fraction(Fraction(endings[most], total), words.raw("things.calls"))
    return words.line(f"brief.outcome.{most}", Fraction=capital(share))


def slowest_hour(by_hour: dict) -> int | None:
    """The hour whose typical wait is longest, of the hours that have one. The earlier hour, if two are level."""
    timed = [hour for hour, reading in by_hour.items() if reading.median is not None]
    return min(timed, key=lambda hour: (-by_hour[hour].median, hour), default=None)


def hours(words: Words, by_hour: dict, mark: tuple = ("", "")) -> list:
    """Under "Typical wait by hour of the call". `by_hour` is hour -> waits.Reading; an hour with too few timed calls has no median.

    Every hour with a wait is on the chart. The sentence names the slowest and gives the range of the rest,
    then says how many hours are blank and why. `mark` is put before and after the slowest hour's name, so a page
    can set it in bold.
    """
    timed = {hour: minutes(reading.median) for hour, reading in by_hour.items() if reading.median is not None}
    blank = len(by_hour) - len(timed)
    line = next(iter(by_hour.values())).needed   # the timed calls an hour needs, as the readings were made
    if not timed:
        return [words.line("brief.hours.none", line=line)]
    slowest = slowest_hour(by_hour)
    others = [timed[hour] for hour in timed if hour != slowest]
    said = {"slowest": mark[0] + words.hour(slowest, said=True) + mark[1], "minutes": timed[slowest], "count": words.count(len(timed))}
    if not others:
        key = "one"
    elif len(others) == 1:
        key, said = "two", {**said, "other": words.hour(next(hour for hour in timed if hour != slowest), said=True), "low": others[0]}
    else:
        key = ("all" if not blank else "some") + ("_flat" if min(others) == max(others) else "")
        said = {**said, "low": min(others), "high": max(others)}
    lines = [words.line(f"brief.hours.{key}", **said)]
    if blank:
        lines.append(words.line("brief.hours.few." + ("one" if blank == 1 else "other"), count=words.count(blank), line=line))
    return lines


def ended(words: Words, listing) -> Line:
    """Under "What people call about, and how it ends". `listing` is an outcomes.Listing."""
    everything = listing.everything.percent("report")
    if listing.most is None:
        return words.line("brief.ended.all", all=everything)
    return words.line("brief.ended.both", all=everything,
                      most=words.call(listing.most.name)["said"], most_percent=listing.most.ending.percent("report"),
                      least=words.call(listing.least.name)["said"], least_percent=listing.least.ending.percent("report"))


def ended_notes(words: Words, listing) -> dict:
    """What goes with the list: the button that opens it past the fold, if it is that long, and why it stops where it does."""
    smaller = listing.smaller_kinds
    return {"show": words.line("brief.ended.fold.show", count=words.count(listing.listed)) if listing.listed > FOLD else None,
            "smaller": words.line("brief.ended.smaller." + ("none" if smaller == 0 else "one" if smaller == 1 else "other"), count=words.count(smaller))}


def brief(words: Words, crime, calls, city_crime, city_calls, call_kinds, median_seconds, slowest_seconds, endings) -> list:
    """ "The month in five sentences" for a zip whose reported crime can be judged."""
    first = measure(words, "crime", crime, city_crime)
    return [first, measure(words, "calls", calls, city_calls, after=first),
            kinds(words, call_kinds), wait(words, median_seconds, slowest_seconds), outcome(words, endings)]


def small_brief(words: Words, crime: rules.Verdict, calls: rules.Verdict) -> list:
    """The lead of a brief for a zip whose reported crime is too few to judge."""
    month, count, ago = words.month(crime.this.month), crime.this.count, crime.year_ago
    lines = [words.line("small.count." + ("none" if count == 0 else "one" if count == 1 else "other"), count=words.number(count), month=month),
             words.line("small.range." + ("none" if flat(crime.this) == "none" else crime.this.side), **usual(words, crime.this))]
    if ago:
        gap = abs(count - ago)
        key = "same" if gap == 0 else ("more" if count > ago else "fewer") + ("_one" if gap == 1 else "")
        lines.append(words.line(f"small.swing.{key}", month=month, year_ago=words.number(ago),
                                difference=words.count(gap), percent=percent(count, ago)))
    lines.append(words.line("small.calls.only"))
    lines.append(words.line(f"small.calls.{calls.status}", month=month, **usual(words, calls.this)))
    return lines


# ------------------------------------------------------------ the brief's page
# What a brief says beyond its opening lines. `b` is a brief.Brief, which holds the figures.

def clock(seconds: int) -> str:
    """Seconds as minutes and seconds, for a table that sets two waits side by side: "17:22"."""
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def moved(now: int, before: int) -> tuple | None:
    """How a count moved against an earlier one, as a direction and a whole percent: ("down", 17). None with nothing to compare."""
    if not before:
        return None
    by = percent(now, before)
    return ("level", 0) if by == 0 else ("up" if now > before else "down", by)


def beside_city(table: dict, now: int, before: int | None) -> str:
    """A change in the table that sets a zip beside the city: "up 18%", "too few" from under 30 before, "no record" with none kept."""
    if before is None:
        return table["no_record"]
    if not in_percent(before):
        return table["few"]
    way, by = moved(now, before)
    return table[way].format(percent=by)


def reported_alt(words: Words, v: rules.Verdict, first: str) -> Line:
    """What a screen reader says in place of the chart of offenses by month. `first` is the chart's first month."""
    offenses = words.raw("brief.reported.offenses." + ("one" if v.this.count == 1 else "other")).format(count=words.number(v.this.count))
    side = "none" if flat(v.this) == "none" else v.this.side      # no offense in any month of the range: "Usually none", never "0 to 0"
    return words.line(f"brief.reported.alt_{side}", first=words.month_year(first), last=words.month_year(v.this.month),
                      offenses=offenses, **usual(words, v.this))


def reported_caption(words: Words, v: rules.Verdict) -> Line:
    """Under the chart of offenses. It names the two newest bars by their color: black, or red or navy when reported crime is unusually high or low."""
    key = f"brief.reported.caption_{v.status}" if v.flagged else "brief.reported.caption"
    return words.line(key, month=words.month(v.this.month), last_month=words.month(v.last.month))


def reported_note(words: Words, v: rules.Verdict, extreme: str | None = None) -> list:
    """Under the chart of offenses, where crime can be judged: this month against the range, last month, and what the rule makes of the two.

    `extreme` is "fewest" or "most" when the month stands alone in two years (brief.extreme).
    """
    named = {"month": words.month(v.this.month), "last_month": words.month(v.last.month)}
    this, last = v.this.side, v.last.side
    most = (this, extreme) in ((rules.BELOW, "fewest"), (rules.ABOVE, "most"))
    lines = [words.line(f"brief.reported.month.{this}" + ("_most" if most else ""), **named)]
    if (last, this) != (rules.INSIDE, rules.INSIDE):
        lines.append(words.line(f"brief.reported.last.{last}" + ("_too" if last == this and last != rules.INSIDE else ""), **named))
    if v.status in (rules.HIGH, rules.LOW):
        lines.append(words.line(f"brief.reported.rule.{v.status}"))
    elif v.status in (rules.ABOVE, rules.BELOW):
        lines.append(words.line(f"brief.reported.rule.{v.status}" + ("_again" if last == this else "")))
    return lines


def type_change(words: Words, kind) -> str | None:
    """Beside a type of offense: how its last 12 months compare with the 12 before. `kind` is a brief.Type.

    A percent from enough the year before; that year's count from fewer; nothing where the records do not reach back.
    """
    t = words.raw("brief.types")
    if kind.before is None:
        return None
    if not kind.percent:
        return t["none_before"] if kind.before == 0 else t["before"].format(count=words.number(kind.before))
    way, by = moved(kind.now, kind.before)
    return t[way].format(percent=by)


def types_notes(words: Words, types: list, line: int) -> dict:
    """What goes with the list of types: the button that opens it past the fold, and why some rows carry a count in place of a percent."""
    return {"show": words.line("brief.types.show", count=words.count(len(types))) if len(types) > FOLD else None,
            "note": words.line("brief.types.note", line=line) if any(t.before is not None and not t.percent for t in types) else None}


def split(words: Words, here: dict, city: dict, line: int) -> list:
    """How the last 12 months' offenses split by the city's three classes, then the city's split. Nothing from under `line` offenses."""
    def shares(counts: dict) -> dict:
        total = sum(counts.values())
        return {name.lower(): int(Fraction(count * 100, total) + Fraction(1, 2)) for name, count in counts.items()}
    if sum(here.values()) < line:
        return []
    lines = [words.line("brief.split.shares", **shares(here))]
    if sum(city.values()) >= line:
        lines.append(words.line("brief.split.city", **shares(city)))
    return lines


def years(words: Words, by_year: list, city_by_year: list, line: int) -> list:
    """Under the counts by year: the first year on record against this one, then the city over the same months."""
    if len(by_year) < 2 or by_year[0][1] < line:
        return []
    (first, then), (_, now) = by_year[0], by_year[-1]
    way, by = moved(now, then)
    lines = [words.line(f"brief.years.{way}", percent=by, year=first)]
    city = moved(city_by_year[-1][1], city_by_year[0][1]) if city_by_year and city_by_year[0][1] else None
    if city:
        key = f"same_{city[0]}" if city[0] == way and way != "level" else city[0]
        lines.append(words.line(f"brief.years.city.{key}", percent=city[1]))
    return lines


def records(words: Words, count: int) -> Line | None:
    """On the button that opens the month's records at the city, of offenses reported or of calls. None in a month with none."""
    if not count:
        return None
    return words.line("brief.records." + ("one" if count == 1 else "other"), count=words.number(count))


def chart_alt(words: Words, v: rules.Verdict, first: str) -> Line:
    """What a screen reader says in place of the chart of calls by month. `first` is the chart's first month."""
    calls = words.raw("brief.chart.calls." + ("one" if v.this.count == 1 else "other")).format(count=words.number(v.this.count))
    return words.line(f"brief.chart.alt_{v.this.side}", first=words.month_year(first), last=words.month_year(v.this.month), calls=calls, **usual(words, v.this))


def chart_pair(words: Words, v: rules.Verdict) -> Line | None:
    """Under the chart of calls by month: where its two black bars sit against the range. None when both are inside."""
    if (v.last.side, v.this.side) == (rules.INSIDE, rules.INSIDE):
        return None
    return words.line(f"brief.chart.pair.{v.last.side}_{v.this.side}", month=words.month(v.this.month), last_month=words.month(v.last.month))


def over_an_hour(words: Words, reading) -> Line | None:
    """The share of timed non-emergency calls that waited more than an hour, as 1 in so many. `reading` is a waits.Reading."""
    if reading.over_an_hour is None:
        return None
    if reading.over_an_hour == 0:
        return words.line("brief.over.none")
    one_in = int(Fraction(reading.timed, reading.over_an_hour) + Fraction(1, 2))
    if one_in <= 1:
        return words.line("brief.over.most")
    return words.line("brief.over.rare") if one_in > 100 else words.line("brief.over.one_in", n=one_in)


def against_city(words: Words, here, city) -> Line:
    """The zip's typical non-emergency wait beside the city's. Both are waits.Reading. Under a minute apart is "about the same"."""
    if here.median is None or city.median is None:
        return words.line("brief.city.few")
    apart = abs(here.median - city.median)
    way = "shorter" if here.median < city.median else "longer"
    if apart == 0:
        return words.line("brief.city.equal")
    if apart < 60:
        return words.line(f"brief.city.same_{way}", seconds=words.raw("brief.city.seconds." + ("one" if apart == 1 else "other")).format(count=apart))
    whole = minutes(apart)
    return words.line(f"brief.city.{way}", minutes=words.raw("brief.city.minutes." + ("one" if whole == 1 else "other")).format(count=words.count(whole)))


def whole_percent(share: float) -> int:
    """A share of a zip that is neither none of it nor all of it, as a whole percent: never 0 and never 100."""
    return min(99, max(1, int(share + 0.5)))


def least(share: float) -> bool:
    """Whether a share of a zip is under half a percent, which rounds to none: it is said as "less than 1%", not "about 1%"."""
    return int(share + 0.5) < 1


def rest_of(words: Words, c) -> str:
    """What the part of a zip outside San Antonio is, as a plain list: "Windcrest and land outside any city"."""
    return words.listed(list(c.names) + ([words.raw("brief.map.rest.outside")] if c.outside else []))


def inside(words: Words, c) -> Line:
    """How much of the zip is inside San Antonio, by area."""
    if c.whole:
        return words.line("brief.map.inside.whole")
    return words.line("brief.map.inside." + ("least" if least(c.inside) else "part"), percent=whole_percent(c.inside), rest=rest_of(words, c))


def locator_alt(words: Words, zip_code: str, c, roads: list) -> list:
    """The brief's map, for someone who cannot see it: what it shows, then how much of the zip is inside the city."""
    shows = words.line("brief.map.alt", zip=zip_code, roads=words.listed(roads)) if roads else words.line("brief.map.alt_no_roads", zip=zip_code)
    return [shows, inside(words, c)]


def locator_caption(words: Words, zip_code: str, c) -> Line:
    """Under the brief's map: what black and hatched mean, and who polices the hatched part."""
    if c.whole:
        return words.line("brief.map.caption.whole", zip=zip_code)
    if c.cities:
        rest = words.raw("brief.map.rest.city" if len(c.cities) == 1 else "brief.map.rest.cities").format(cities=words.listed(c.names))
        if c.outside:
            rest = words.raw("brief.map.rest.and_outside").format(cities=rest)
    else:
        rest = words.raw("brief.map.rest.outside")
    return words.line("brief.map.caption." + ("least" if least(c.inside) else "part"), zip=zip_code, percent=whole_percent(c.inside), rest=rest)


def covers(words: Words, zip_code: str, c) -> Line:
    """Where the zip's figures stop: the last line of "How to read this"."""
    if c.whole:
        return words.line("brief.read.covers.whole")
    parts = (["city" if len(c.cities) == 1 else "cities"] if c.cities else []) + (["outside"] if c.outside else [])
    return words.line("brief.read.covers." + "_".join(parts), zip=zip_code, cities=words.listed(c.names))


def read_lines(words: Words, b) -> list:
    """ "How to read this", at the foot of a brief: a list of lines, each a list of the sentences it joins.

    The terms come in the order the page uses them. A brief whose crime is too few to judge starts with what that
    means and what it covers here. What a call is has been said in the section on calls. The last line says where
    the zip's figures stop: what part of it another police force covers, or none does.
    """
    fixed = lambda name: Line(f"ui.brief.read.{name}", words.raw(f"ui.brief.read.{name}"))
    lines = []
    if b.small:
        here = ("crime" if b.calls.judged else "all") + ("_kinds" if b.kinds.few else "")
        lines.append([fixed("few"), words.line(f"brief.read.here.{here}")])
    lines += [[fixed("usual")], [fixed("unusual")]]
    if b.timed is not None:
        lines.append([words.line("brief.read.waits", percent=int(b.timed * 100 + Fraction(1, 2)))])
    lines.append([fixed("no_report")])
    lines.append([covers(words, b.zip_code, b.coverage)])
    return lines


def brief_page(words: Words, b, crime_from: str | None = None, calls_from: str | None = None) -> dict:
    """Every sentence on a brief's page that is filled from its figures.

    `crime_from` and `calls_from` are the first month each chart of months shows: two years back, or the first month
    on file where the city's records start later than that.
    """
    two_years_back = months.shift(b.month, -24)
    wait = b.waited.non_emergency
    if b.small:
        lead = small_brief(words, b.crime, b.calls)
    else:
        call_kinds = [(kind.name, kind.verdict) for kind in b.kinds.judged]
        lead = brief(words, b.crime, b.calls, b.city_crime, b.city_calls, call_kinds, wait.median, wait.nine_in_ten, b.listing.everything.counted())
    return {
        "lead": lead,
        "reported_alt": reported_alt(words, b.crime, crime_from or two_years_back),
        "reported_caption": reported_caption(words, b.crime),
        "reported_note": [] if b.small else reported_note(words, b.crime, b.crime_extreme),
        "types": types_notes(words, b.types, PERCENT_FROM),
        "split": split(words, b.split, b.city_split, PERCENT_FROM),
        "years": years(words, b.by_year, b.city_by_year, PERCENT_FROM),
        "records": records(words, b.crime.this.count),
        "calls_records": records(words, b.calls.this.count),
        "chart_alt": chart_alt(words, b.calls, calls_from or two_years_back),
        "pair": chart_pair(words, b.calls),
        "over": over_an_hour(words, wait),
        "hours": hours(words, b.waited.by_hour),
        "ended": ended(words, b.listing),
        "ended_notes": ended_notes(words, b.listing),
        "city": against_city(words, wait, b.city_wait),
        "inside": inside(words, b.coverage), "map_caption": locator_caption(words, b.zip_code, b.coverage),
        "read": read_lines(words, b),
    }


def keep_in_mind(words: Words, said: dict) -> list:
    """What goes with a brief's figures wherever they are taken, in its copy as text and in its data file: what a call
    is, whether or not the page's foot says it, then each line of the page's "How to read this"."""
    call = words.raw("ui.brief.read.call")
    read = [" ".join(line.text for line in group) for group in said["read"]]
    return [call] + [line for line in read if line != call]


def brief_text(words: Words, b, said: dict, address: str, last_day: str, pulled: str, receipts=None, english: str | None = None) -> str:
    """The brief as plain text: what its copy button copies, and the file beside the page. Every list is whole here.
    `receipts` gives the address of the receipt for each flagged measure, which goes with that measure's line: under
    "crime" and "calls" the zip's two, and under "kinds" one for each flagged kind of call, by the city's name for it."""
    receipts = receipts or {}
    t, ui = words.raw("brief.text"), words.raw("ui.brief")
    month, v = words.month(b.month), b.calls
    status = lambda verdict: ui["status"][verdict.status]
    lower = lambda text: text[:1].lower() + text[1:]

    def kind(listed) -> str:
        r = listed.verdict.this
        fields = dict(name=words.call(listed.name)["label"], count=words.number(r.count), usual=usual_said(words, r))
        if listed.name in receipts.get("kinds", {}):       # unusually high or low: its receipt's address goes with it
            return t["kind_flagged"].format(**fields, status=lower(status(listed.verdict)), address=receipts["kinds"][listed.name])
        return t["kind_out" if listed.verdict.status in OUTSIDE else "kind"].format(**fields, status=lower(status(listed.verdict)))

    lines = [t["title"].format(zip=b.zip_code, month=words.month_year(b.month)), "", " ".join(line.text for line in said["lead"]),
             t["where"].format(inside=said["inside"].text), ""]

    # Reported crime: the month, every type over 12 months with the 12 before, the split, and the year so far.
    crime = b.crime
    offenses = words.raw("brief.reported.offenses." + ("one" if crime.this.count == 1 else "other")).format(count=words.number(crime.this.count))
    lines.append(" ".join([t["crime_none" if flat(crime.this) == "none" else "crime"].format(month=month, offenses=offenses, status=status(crime), low=words.number(crime.this.usual_low),
                                             high=words.number(crime.this.usual_high))] + [line.text for line in said["reported_note"]]
                          + ([t["receipt"].format(address=receipts["crime"])] if "crime" in receipts else [])))
    if b.types:
        listed = "; ".join((t["type_alone"] if kind.before is None else t["type"]).format(
            name=words.offense(kind.name)["label"], now=words.number(kind.now), before=words.number(kind.before or 0)) for kind in b.types)
        lines.append(" ".join([t["types" if b.types_compared else "types_alone"].format(items=listed)] + [line.text for line in said["split"]]))
    if b.by_year:
        key = "years_january" if months.split(b.month)[1] == 1 else "years"
        counted = ", ".join(t["year"].format(year=year, count=words.number(count)) for year, count in b.by_year)
        lines.append(" ".join([t[key].format(month=month, items=counted)] + [line.text for line in said["years"]] + [ui["crime"]["caveat"]]))
    lines.append("")
    lines.append(" ".join([calls_line(words, v)]
                          + ([t["receipt"].format(address=receipts["calls"])] if "calls" in receipts else [])))
    parts = [t["part"].format(heading=ui["kinds"][name], items="; ".join(kind(listed) for listed in part))
             for name, part in (("outside", b.kinds.outside), ("inside", b.kinds.inside), ("officers", b.kinds.officers), ("few", b.kinds.few)) if part]
    if parts:
        lines.append(" ".join([t["kinds"].format(month=month)] + parts))
    crisis = lifeline(words, [listed.name for part in (b.kinds.outside, b.kinds.inside, b.kinds.officers, b.kinds.few) for listed in part])
    if crisis:          # under the kinds of call, as on the page
        lines.append(crisis)

    wait, emergency = b.waited.non_emergency, b.waited.emergency
    waited = [t["waits_few"].format(timed=words.number(wait.timed)) if wait.median is None else
              t["waits"].format(half=minutes(wait.median), three=minutes(wait.three_in_four), nine=minutes(wait.nine_in_ten), timed=words.number(wait.timed))]
    if said["over"]:
        waited.append(said["over"].text)
    waited.append(t["emergency_few"].format(timed=words.number(emergency.timed)) if emergency.median is None else
                  t["emergency"].format(minutes=minutes(emergency.median), timed=words.number(emergency.timed)))
    lines.append(" ".join(waited + [line.text for line in said["hours"]]))

    def ending(name: str, ending) -> str:
        return t["ended_item"].format(name=name, count=words.number(ending.calls), percent=ending.percent("report"))

    listing = b.listing
    ended_lines = []
    if listing.people:
        ended_lines.append(t["ended"].format(items="; ".join(ending(words.call(row.name)["label"], row.ending) for row in listing.people)))
    if listing.officers:
        ended_lines.append(t["ended_officers"].format(items="; ".join(ending(words.call(row.name)["label"], row.ending) for row in listing.officers)))
    if listing.smaller_kinds:
        ended_lines.append(t["ended_smaller"].format(name=smaller_label(words, listing), count=words.number(listing.smaller.calls),
                                                     percent=listing.smaller.percent("report")))
    lines.append(" ".join(ended_lines + [said["ended"].text, said["ended_notes"]["smaller"].text]))

    beside = lambda now, before: beside_city(ui["city"], now, before)
    lines.append(t["city"].format(
        month=month, here=beside(v.this.count, v.year_ago), city=beside(b.city_calls.this.count, b.city_calls.year_ago),
        here_year=beside(*b.calls_year), city_year=beside(*b.city_calls_year),
        wait=ui["city"]["few"] if wait.median is None else clock(wait.median),
        city_wait=ui["city"]["few"] if b.city_wait.median is None else clock(b.city_wait.median)) + " " + said["city"].text)
    mind = keep_in_mind(words, said)
    lines += ["", words.raw("receipt.text.rule"), t["mind"].format(lines=" ".join(mind)) + " " + words.raw("receipt.text.ranking"),
              t["source"].format(records=" ".join(line.text for line in dates(words, last_day, pulled))) + " " + today(words, pulled).text,
              *copy_translated(words, english), "",
              cited(words, cite(words, "brief", address, b.month, b.zip_code)), t["address"].format(address=address)]
    return "\n".join(lines) + "\n"


def smaller_label(words: Words, listing) -> str:
    """The name of the last row of "how it ends": the kinds with under 50 calls, added together."""
    ui = words.raw("ui.brief.ended")
    return ui["smaller_one"] if listing.smaller_kinds == 1 else ui["smaller"].format(count=words.count(listing.smaller_kinds))
