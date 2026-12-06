"""The site's sentences in Spanish, and docs/sentences-es.md, the page that lists them.

    python -m sazips.spanish > docs/sentences-es.md

`sazips/strings/es.toml` is written a part at a time. A part names the tables of the English strings file it holds
(`[[part]]`), and holds every string of them, under the English key and with the English fields. This module reads
the file, fills each Spanish string the way a reader meets it, gives every such text to be read back into English
(`sazips.readback`), and writes the page that sets each beside its English and beside what Google read it back as.
It words nothing: a test keeps the page in step with the two strings files and the readings.

How a string is filled:

- A sentence, with the figures of its most recent real use over the counts pinned under tests/fixtures. They are the
  catalogue's own examples (`sazips.catalogue`), run with the Spanish words. A sentence the pinned counts have not
  needed yet is filled with made-up figures, and the page says so.
- A part of a sentence, alone and inside a sentence, because a word alone can come back as another sense of itself.
  A sentence that only puts a part in its place is under `readback` in the Spanish file, and no page shows it.
- A fixed label, as it is.

The Spanish words are laid over the English ones to run the site's own code, so a sentence of a part not written
yet would come out half English. Such an English string is marked, and a text with a mark in it is never read back:
a part that leans on a string the file does not hold is refused.

Each sentence is the owner's to approve, a part at a time (`open`, then `approved_on`). The standard library only.
"""

from __future__ import annotations

import datetime
import difflib
import json
import string
import sys
import tomllib
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from . import catalogue, corrections, months, rules, sentences

STRINGS = Path(__file__).parent / "strings"
SPANISH, ENGLISH, READINGS = STRINGS / "es.toml", STRINGS / "en.toml", STRINGS / "readback.json"
UNREAD = "not read yet"
OPEN, CLOSE = "\u27e6", "\u27e7"        # around an English string the Spanish file does not hold yet
# What the Spanish file holds that is no part's: the plain names, the form a count of a kind of call takes with them,
# the sentences that only put a word in its place, and what was tried and dropped. `sazips.names` reads the first two.
APART = ("names.", "brief.kinds.counted.", "readback.", "tried.")
WHOLE = ("names", "readback", "tried", "part")      # tables of the Spanish file that are not laid over the English ones
FRAMES = {"change": {"count", "change", "city"}, "fraction": {"Fraction"}, "usual": {"count", "usual"}, "area": {"area"}, "beside": {"change"}}     # and the fields of each
EXAMPLE, MADE_UP, ALONE, FRAMED = "example", "made up", "as it is", "in its place"
THIS, LAST = "2026-10", "2026-09"       # the months a made-up figure is said for


def toml(path: Path) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def strings(table: dict, prefix: str = ""):
    """Every string of a strings file with its key, in the file's order. A list of strings is one, under one key."""
    for name, value in table.items():
        if isinstance(value, dict):
            yield from strings(value, f"{prefix}{name}.")
        elif isinstance(value, str) or (isinstance(value, list) and value and all(isinstance(item, str) for item in value)):
            if prefix:      # a word at the top of the file is about the file, not one of the site's
                yield prefix + name, value


def fields(text: str) -> set:
    """The names in a string's {braces}."""
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def held(spanish: dict) -> tuple:
    """The tables the file's parts hold, as the start of their keys."""
    return tuple(prefix for part in spanish.get("part", []) for prefix in part["holds"])


def load(path: Path | None = None, english: Path | None = None) -> dict:
    """The Spanish file, refused unless each part holds every string of its tables, as the English file has them."""
    path = path or SPANISH
    spanish, source = toml(path), toml(english or ENGLISH)
    parts = spanish.get("part", [])
    if not (isinstance(parts, list) and all(isinstance(part, dict) for part in parts)):
        raise ValueError(f"{path}: the parts are a list, each under [[part]]")
    for part in parts:
        holds = part.get("holds")
        if not (isinstance(part.get("name"), str) and part["name"].strip()) or not (isinstance(holds, list) and holds and all(
                isinstance(prefix, str) and prefix.endswith(".") and not prefix.startswith(APART) for prefix in holds)):
            raise ValueError(f"{path}: a part needs a name and the tables it holds, each ending in a dot")
        if ("approved_on" in part) == bool(part.get("open")):
            raise ValueError(f"{path}: the part {part['name']!r} is open, or gives the day it was approved, and not both")
        if "approved_on" in part:
            try:
                datetime.date.fromisoformat(part["approved_on"])
            except (TypeError, ValueError):
                raise ValueError(f"{path}: the day the part {part['name']!r} was approved is a year, a month and a day") from None
    prefixes = held(spanish)
    theirs = {key: value for key, value in strings(source) if key.startswith(prefixes) and not key.startswith(APART)} if prefixes else {}
    ours = {key: value for key, value in strings(spanish) if not key.startswith(APART)}
    for prefix in prefixes:
        if sum(1 for other in prefixes if other.startswith(prefix)) != 1:
            raise ValueError(f"{path}: the table {prefix!r} is held twice")
        if not any(key.startswith(prefix) for key in theirs):
            raise ValueError(f"{path}: the English file has nothing under {prefix!r}")
    missing, extra = [key for key in theirs if key not in ours], [key for key in ours if key not in theirs]
    if missing or extra:
        raise ValueError(f"{path}: its parts do not hold what the English file has under their tables: "
                         f"{'missing ' + ', '.join(missing[:5]) if missing else 'not in a part, or not in English: ' + ', '.join(extra[:5])}")
    for key, value in ours.items():
        english_value = theirs[key]
        if type(value) is not type(english_value) or (isinstance(value, list) and len(value) != len(english_value)):
            raise ValueError(f"{path}: {key} is not what it is in English: a string, or a list as long")
        pairs = list(zip(value, english_value)) if isinstance(value, list) else [(value, english_value)]
        for text, english_text in pairs:
            if not text.strip() and english_text.strip():
                raise ValueError(f"{path}: {key} is blank")
            if fields(text) != fields(english_text):
                raise ValueError(f"{path}: {key} does not have the English string's fields: {sorted(fields(text) ^ fields(english_text))}")
    frames = spanish.get("readback", {})
    for name, needed in FRAMES.items():
        if prefixes and fields(frames.get(name, "") if isinstance(frames.get(name, ""), str) else "") != needed:
            raise ValueError(f"{path}: the sentence a part of a sentence is read back in is missing, or lacks its field: readback.{name}")
    tried = spanish.get("tried", {})
    for key, texts_tried in (tried.items() if isinstance(tried, dict) else [("tried", None)]):
        if key.partition("[")[0] not in ours or not (isinstance(texts_tried, list) and texts_tried and all(isinstance(text, str) and text.strip() for text in texts_tried)):
            raise ValueError(f"{path}: what was tried for {key!r} is not a list of Spanish texts under a key some part holds")
    return spanish


def still_open(spanish: dict) -> list:
    """The parts the owner has not approved yet, by name."""
    return [part["name"] for part in spanish.get("part", []) if part.get("open")]


# ------------------------------------------------------------------ the Spanish words, laid over the English ones

def borrowed(value):
    """An English value the Spanish file does not hold, with each of its strings marked."""
    if isinstance(value, str):
        return OPEN + value + CLOSE
    if isinstance(value, list):
        return [borrowed(item) for item in value]
    if isinstance(value, dict):
        return {name: borrowed(item) for name, item in value.items()}
    return value


def over(ours, theirs):
    if isinstance(ours, dict) and isinstance(theirs, dict):
        merged = {name: over(ours[name], item) if name in ours else borrowed(item) for name, item in theirs.items()}
        return {**merged, **{name: item for name, item in ours.items() if name not in theirs}}
    return ours


def words(spanish: dict, english: dict) -> sentences.Words:
    """The site's words in Spanish where the file holds them, and in English, marked, where it does not yet."""
    table = over({name: item for name, item in spanish.items() if name not in WHOLE}, english)
    return sentences.Words({**table, **{name: spanish[name] for name in WHOLE if name in spanish}}, language="es")


def site(language: str = "es") -> sentences.Words:
    """The words the Spanish site is built from: every part approved by the owner, and no string still the English one."""
    if language != "es":
        raise ValueError(f"the site is written in English and Spanish, and has no words for {language!r}")
    spanish = load()
    if still_open(spanish):
        raise ValueError("the Spanish site is built only from parts the owner has approved, and these wait on him: " + ", ".join(still_open(spanish)))
    ours = words(spanish, toml(ENGLISH))
    borrowed_still = [key for key, value in strings(ours.table) if OPEN in (value if isinstance(value, str) else " ".join(value))]
    if borrowed_still:
        raise ValueError("the Spanish site cannot be built: the Spanish file does not hold " + ", ".join(borrowed_still[:5]))
    return ours


def whole(text: str) -> bool:
    """Whether a filled text is all Spanish: no string in it was borrowed from the English file."""
    return OPEN not in text


# ------------------------------------------------------------------ each string, filled

@dataclass(frozen=True)
class Text:
    key: str                # the string it fills; a list's are numbered, "numbers.words[2]"
    how: str                # EXAMPLE, MADE_UP, ALONE or FRAMED
    where: str              # for an example, where the site said it
    spanish: str
    english: str | None     # the English string filled the same way; none for a sentence only the Spanish file has


def numbers(key: str) -> dict:
    """The made-up count and usual range a string is filled with, picked so that the sentence adds up: a count
    above, inside or below its range as the string's own key says, and a range of one number or of none where the
    string is the one for that."""
    last = key.rpartition(".")[2]
    named = last.split("_")
    side = 0 if "below" in named or "low" in named else 1 if "inside" in named else 2
    if key.startswith("front.city."):
        return {"count": (10409, 11500, 12410)[side], "low": 11022, "high": 12093}
    if key.startswith("receipt."):              # a flag: the side is the nearest word in the key that names one
        words_of = [word for part in reversed(key.split(".")) for word in part.split("_")]
        low = next((word in ("below", "low", "lowest") for word in words_of if word in ("below", "low", "lowest", "above", "high", "highest")), True)
        if "none" in words_of:
            return {"count": 2, "low": 0, "high": 0}
        if "flat" in words_of:
            return {"count": 2 if low else 6, "low": 4, "high": 4}
        if key.startswith("receipt.kind."):
            return {"count": 2 if low else 12, "low": 3, "high": 9}
        if key.startswith("receipt.city."):
            return {"count": 10409 if low else 12410, "low": 11022, "high": 12093}
        return {"count": 247 if low else 351, "low": 269, "high": 334}
    if key.startswith(("card.reading.none.", "usual.none")) or ".none." in key:
        return {"count": 2, "low": 0, "high": 0}
    if key.startswith(("card.reading.flat.", "usual.flat")) or ".flat." in key:
        return {"count": (2, 4, 6)[side], "low": 4, "high": 4}
    if key.startswith("brief.kinds."):          # one kind of call: a dozen calls against a usual handful
        return {"count": (2, 5, 12)[side], "low": 3, "high": 9}
    if key.startswith("brief.hours."):          # minutes of typical wait, hour by hour
        return {"count": 20, "low": 11, "high": 39}
    if key.startswith("small.calls."):          # its calls, which can be judged
        return {"count": (137, 180, 243)[side], "low": 156, "high": 220}
    if key.startswith("small."):                # a zip whose crime is too few to judge
        return {"count": (1, 3, 11)[side], "low": 2, "high": 9}
    if key.startswith(("brief.reported.offenses.", "brief.chart.calls.")):      # a count in a chart's words, in a small zip
        return {"count": 12, "low": 0, "high": 19}
    if key == "brief.types.before":             # a type of offense with under 30 the year before
        return {"count": 25, "low": 12, "high": 31}
    if key.startswith("change.from."):
        return {"count": 25, "low": 12, "high": 31}
    if last == "few":
        return {"count": 3, "low": 0, "high": 6}
    return {"count": (289, 350, 409)[side], "low": 310, "high": 398}


def figures(w: sentences.Words, key: str = "") -> dict:
    """Made-up figures, said in the language of `w`, for a string the pinned counts have not needed yet."""
    made = {name: w.number(number) for name, number in numbers(key).items()}
    made.update({"month": w.month(THIS), "last_month": w.month(LAST), "year": 2026, "judged": w.count(51), "normal": w.count(48), "inside": w.count(43),
                 "flagged": w.count(3), "Flagged": sentences.capital(w.count(3)), "With": sentences.capital(w.count(2)),
                 "Outside": sentences.capital(w.count(8)), "zip": "78216", "percent": 5 if key.startswith("city_change.") else 9,
                 "zips": "78209" if key == "front.map.alt_quiet_one" else w.listed(["78209", "78231", "78259"]),
                 "things": w.raw("things.calls"), "maker": w.raw("ui.site.maker"), "name": w.raw("ui.site.name"), "tagline": w.raw("ui.site.tagline"),
                 "list": w.raw("front.zip.list"), "who": w.raw("card.title.city"), "pulled": w.day("2026-11-29"), "last_day": w.day("2026-10-31")})
    made["change"] = w.raw("change.up" if key.startswith("front.city.") else "change.down").format(**made)
    made["flags"] = " ".join(w.raw(f"front.map.alt_{side}").format(zips=zips) for side, zips in (("high", "78235"), ("low", w.listed(["78216", "78240"]))))
    made["counted"] = w.raw("card.counted.other").format(**made)
    made["reading"] = w.raw("card.reading.low").format(low=w.number(443), high=w.number(583))
    made["headline"] = w.raw("front.headline.some").format(**made)
    made["fraction"] = w.raw("fractions")["1/10"].format(**made)
    made["a"], made["b"], made["c"] = (sentences.counted(w, kind, count) for kind, count in (("Fight", 11), ("Disturbance", 3), ("Theft", 1)))
    if key.startswith(BRIEF):
        made.update(of_a_brief(w, key, made))
    if key.startswith(RECEIPT):
        made.update(of_a_receipt(w, key, made))
    if key.startswith(PAGES):
        made.update(of_a_page(w, key, made))
    if key.startswith(TRANSLATED):
        made["address"] = f"{SPANISH_SITE}/78216/2026-10"       # the letter names the page a reader is on, at the translated site
    return made


BRIEF = ("brief.", "small.", "look.", "places.", "ui.brief.", "ui.look.", "ui.records.")      # the tables whose made-up figures are a brief's


def of_a_brief(w: sentences.Words, key: str, made: dict) -> dict:
    """The made-up figures of a brief's strings, each said by the words the brief itself would fill it with."""
    count = numbers(key)["count"]
    kind = lambda name, n, told=False, side="high": w.raw("brief.kinds.item." + ("told." if told else "") + side).format(
        counted=sentences.counted(w, name, n), low=w.number(3), high=w.number(9))
    lower = lambda label: label[:1].lower() + label[1:]
    two, three = w.raw("lists.two"), w.raw("lists.three")
    text = w.raw("brief.text")
    more = {"line": 50, "day": w.day("2026-10-31"), "n": 8, "all": 29, "median": 17, "slowest": w.hour(13, said=True), "other": w.hour(16, said=True),
            "minutes": 55, "Fraction": sentences.capital(w.fraction(Fraction(2, 3), w.raw("things.calls"))),
            "seconds": w.raw("brief.city.seconds.other").format(count=12), "year_ago": w.number(8), "difference": w.count(3),
            "cities": w.listed(["Castle Hills", "Balcones Heights"]), "roads": w.listed(["I-10", "Loop 410", "US 281"]),
            "rest": w.listed(["Windcrest", w.raw("brief.map.rest.outside")]), "most": w.call("Shoplifting")["said"], "least": w.call("Burglary Alarm")["said"],
            "most_percent": 88, "least_percent": 3, "property": 66, "person": 28, "society": 7, "first": w.month_year("2024-10"), "last": w.month_year(THIS),
            "offenses": w.raw("brief.reported.offenses.other").format(count=made["count"]), "calls": w.raw("brief.chart.calls.other").format(count=made["count"]),
            "status": w.raw("ui.brief.status")[("below", "inside", "above")[0 if count < 310 else 1 if count <= 398 else 2]],
            "now": w.number(82), "before": w.number(75), "usual": w.raw("usual.range").format(low=w.number(3), high=w.number(9)),
            "half": 17, "three": 31, "nine": 68, "timed": w.number(2310), "address": "https://sazips.com/78213/2026-10",
            "here": w.raw("ui.brief.city.down").format(percent=17), "city": w.raw("ui.brief.city.down").format(percent=5),
            "here_year": w.raw("ui.brief.city.down").format(percent=12), "city_year": w.raw("ui.brief.city.down").format(percent=3),
            "wait": "17:22", "city_wait": "17:34", "lines": w.raw("ui.brief.read.call"), "heading": w.raw("ui.brief.kinds.outside"),
            "records": w.raw("dates.records").format(last_day=w.day("2026-10-31"), pulled=w.day("2026-11-29")), "inside": w.raw("brief.map.inside.whole"),
            "name": w.call("Fight")["label"], "judged": w.count(14), "Outside": sentences.capital(w.count(5)), "flagged": "", "counted": sentences.counted(w, "Fight", count)}
    if key.startswith("brief.hours."):                          # a count of hours, said as a count of hours is
        more["count"] = w.count(4 if ".few." in key else 20)
    if key.startswith(("brief.city.shorter", "brief.city.longer")):
        more["minutes"] = w.raw("brief.city.minutes.other").format(count=w.count(4))
    if key.startswith(("brief.text.emergency", "ui.brief.waits.minutes")):
        more["minutes"] = 9
    if key.startswith(("brief.read.covers.city", "brief.map.rest.city")) and not key.endswith("cities") and "cities_" not in key:
        more["cities"] = "Windcrest"                            # one city, where the string speaks of one
    if key == "brief.map.caption.least":
        more["rest"] = w.raw("brief.map.rest.city").format(cities="Windcrest")
    if key.startswith("brief.text.type"):
        more["name"] = w.offense("Larceny/Theft Offenses")["label"]
    if key == "brief.text.ended_smaller":
        more["name"], more["count"] = w.raw("ui.brief.ended.smaller").format(count=w.count(60)), w.number(412)
    if key.startswith(("brief.text.kind", "brief.text.ended_item")):
        more["count"] = w.number(12)
    if key.startswith("brief.text.kind"):       # a kind's reading follows its usual range, in small letters
        more.update(status=lower(w.raw("ui.brief.status.above")), address="https://sazips.com/78213/2026-10/calls/Fight")
    if key == "brief.text.title":
        more["month"] = w.month_year(THIS)
    if key.startswith("look."):
        more["a"], more["b"] = w.raw("areas.names")["NORTH"], w.raw("areas.names")["EAST"]
    if key.startswith("brief.text.crime") or key == "brief.text.calls":      # a count below its usual range, and its reading
        more.update(offenses=w.raw("brief.reported.offenses.other").format(count=w.number(171)), count=w.number(171), low=w.number(197), high=w.number(265),
                    status=w.raw("ui.brief.status.below"))
    if key == "brief.text.crime_none":          # and one where there are usually none
        more.update(offenses=w.raw("brief.reported.offenses.other").format(count=w.number(2)), status=w.raw("ui.brief.status.above"))
    if key.startswith(("ui.brief.ended.calls", "ui.brief.waits.calls")):
        more["count"] = w.number(412)
    if key.startswith(("brief.kinds.fold.", "brief.ended.fold.", "brief.types.show", "brief.ended.smaller.", "ui.brief.ended.smaller")):
        more["count"] = w.count(14)
    if key.startswith("brief.records."):
        more["count"] = w.number(171)
    # The lists a brief's lines carry, each made of the brief's own smaller lines.
    if key.startswith(("brief.kinds.flagged.", "brief.kinds.rest.")):
        told = key.startswith("brief.kinds.flagged.") and not key.endswith("mixed")
        if key.startswith("brief.kinds.rest."):                 # the rest are a single month outside their range
            side, counts = "above", (12, 14, 11)
        else:
            side, counts = ("low", (2, 1, 2)) if key.endswith("low") else ("high", (12, 14, 11))
        loud, vehicle, disturbance = (kind(name, n, told, side) for name, n in zip(("Disturbance Loud Music", "Suspicious Vehicle", "Disturbance"), counts))
        size = key.rpartition(".")[2].split("_")[0]
        more["items"] = loud if size == "one" else two.format(a=loud, b=vehicle) if size in ("many", "two") else three.format(a=loud, b=vehicle, c=disturbance)
        more["Flagged"] = sentences.capital(w.count(4 if size == "more" else 2))
    if key.startswith("brief.text.types"):
        more["items"] = "; ".join(text["type"].format(name=w.offense(name)["label"], now=w.number(now), before=w.number(before))
                                  for name, now, before in (("Larceny/Theft Offenses", 82, 75), ("Assault Offenses", 40, 38)))
    if key.startswith("brief.text.years"):
        more["items"] = ", ".join(text["year"].format(year=year, count=w.number(n)) for year, n in ((2024, 2310), (2025, 2105), (2026, 1984)))
    if key == "brief.text.part":
        more["items"] = "; ".join(text["kind_out"].format(name=w.call(name)["label"], count=w.number(n), usual=w.raw("usual.range").format(low=low, high=high),
                                                         status=sentences.capital(w.raw("ui.brief.status.above"))[:1].lower() + w.raw("ui.brief.status.above")[1:])
                                  for name, n, low, high in (("Fight", 12, 3, 9), ("Welfare Check", 120, 79, 113)))
    if key in ("brief.text.ended", "brief.text.ended_officers"):
        more["items"] = "; ".join(text["ended_item"].format(name=w.call(name)["label"], count=w.number(n), percent=percent)
                                  for name, n, percent in (("Shoplifting", 412, 88), ("Burglary Alarm", 380, 3)))
    return more


RECEIPT = ("receipt.", "ui.receipt.")       # the tables whose made-up figures are a receipt's
NAMED = {"one": "Destruction/Damage/Vandalism of Property", "plural": "Larceny/Theft Offenses", "feminine": "Counterfeiting/Forgery",
         "feminine_plural": "Weapon Law Violations"}       # a type of offense of each gender and number a name can have


def of_a_receipt(w: sentences.Words, key: str, made: dict) -> dict:
    """The made-up figures of a receipt's strings, each said by the words the receipt itself would fill it with."""
    count = numbers(key)["count"]
    last = key.rpartition(".")[2]
    theft, vandalism, assault = "Larceny/Theft Offenses", "Destruction/Damage/Vandalism of Property", "Assault Offenses"
    types = lambda names: sentences.capital(w.listed(w.named(name) for name in names))
    text, per_day = w.raw("receipt.text"), ("8.7", "10.8")
    more = {"first": w.month_year("2025-09"), "last": w.month_year(THIS), "last_rate": "8.1", "rate": "8.0", "average": "9.8",
            "days": w.days(LAST, THIS), "reports": w.number(231), "address": "https://sazips.com/78216/2026-10/offenses",
            "records": w.raw("dates.records").format(last_day=w.day("2026-10-31"), pulled=w.day("2026-11-29")),
            "claim": w.raw("receipt.headline.flagged").format(zip="78216", count=w.number(247), month=w.month(THIS), low=w.number(269), high=w.number(334)),
            "kind": w.call("Fight")["label"], "city": "Fight", "counted": sentences.counted(w, "Fight", count), "status": w.raw("ui.receipt.low"),
            "type": w.named(theft), "Types": types([vandalism]) if last in ("one", "it") else types([theft, assault]), "count": w.number(count),
            "lines": w.raw("receipt.mind.low"), "name": w.offense(theft)["label"], "usual": w.raw("usual.range").format(low=w.number(61), high=w.number(98)),
            "said": w.offense(NAMED.get(last, theft))["said"]}
    if key.startswith(("receipt.chart.", "receipt.calls.chart.", "receipt.kind.chart.", "receipt.city.chart")):     # a chart counts by the day
        more["low"], more["high"] = per_day
    if key.startswith("receipt.kind.chart."):                   # a kind the zip had none of, and then a few
        more["last_rate"], more["rate"] = "0.1", "0.2"
    if key.endswith(".table"):                                  # the 12 months before last month
        more["first"], more["last"] = w.month_year("2025-09"), w.month_year("2026-08")
    if last in ("lowest", "highest"):                           # since the city's records begin
        more["first"] = w.month_year("2023-01")
    if key.startswith("receipt.types.before.") and last == "all":
        more["count"] = w.count(3)
    if key == "receipt.source.open":
        more["count"] = w.number(498)
    if key == "receipt.calls.kinds.most.low" or key == "receipt.calls.kinds.most.high":      # a kind inside a sentence
        more["kind"] = w.call("Disturbance")["said"]
    if key == "receipt.kind.why.first":
        more["month"] = w.month_year("2026-01")
    if key in ("receipt.text.month",):                          # a month of the list, as a chart's axis writes it
        more["month"], more["rate"] = w.month_year("2025-09", short=True), "9.4"
    if key.startswith(("receipt.text.title", "receipt.calls.text.title", "receipt.kind.text.title", "receipt.city.text.title")):
        more["month"] = w.month_year(THIS)
    if key.endswith("text.months"):
        more["items"] = w.raw("lists.comma").join(text["month"].format(month=w.month_year(month, short=True), rate=rate)
                                                  for month, rate in (("2025-09", "9.4"), ("2025-10", "10.1"), ("2025-11", "8.9")))
    if key.endswith(("text.types", "text.officers")):
        rows = (("Larceny/Theft Offenses", 71, 61, 98), ("Assault Offenses", 44, 38, 57)) if key == "receipt.text.types" else None
        calls = (("Traffic Stop", 96, 110, 187), ("Patrol By", 31, 36, 64)) if key.endswith("officers") else \
            (("Disturbance", 213, 223, 278), ("Suspicious Vehicle", 34, 39, 77))
        named = [(w.offense(name)["label"], *rest) for name, *rest in rows] if rows else [(w.call(name)["label"], *rest) for name, *rest in calls]
        more["items"] = "; ".join(text["type"].format(name=name, count=w.number(n), usual=w.raw("usual.range").format(low=w.number(low), high=w.number(high)))
                                  for name, n, low, high in named)
    if key == "receipt.text.type":
        more["count"] = w.number(71)
    if key.startswith("receipt.report_mail.") or key.startswith("receipt.city.report_mail."):
        more["month"] = w.month_year(THIS)
    return more


PAGES = ("methods.", "questions.", "corrections.", "data.", "ui.methods.", "ui.questions.", "ui.corrections.", "ui.about.", "ui.index.", "ui.copy.")
TRANSLATED = "ui.translation."      # what a page of a translated site says about itself: no English page shows it
SPANISH_SITE = "https://es.sazips.com"
SITE = "https://sazips.com"
WAS, NOW = corrections.Reading(rules.INSIDE, 336, 290, 360), corrections.Reading(rules.BELOW, 286, 290, 360)       # a reading the city's change moved
MOVED = corrections.Moved("2026-08", corrections.CRIME, "78201", "", False, WAS, NOW)
CITED = {"brief": "78216/2026-10", "front": "2026-10", "zips": "2026-10/zips", "methods": "methods", "questions": "questions", "about": "about",
         "corrections": "corrections", "receipt.zip": "78216/2026-10/offenses", "receipt.calls": "78216/2026-10/calls",
         "receipt.kind": "78216/2026-10/calls/fight", "receipt.city": "2026-10/offenses"}      # a page of each kind a cite line is written for


def a_pull(key: str) -> corrections.Entry:
    """A made-up pull set beside the one before it, such that the corrections log says the line `key` names of it."""
    last = key.rpartition(".")[2]
    figures = 0 if last.endswith("_none") else 1 if last.endswith("_one") else 12
    several = months.span("2026-06", "2026-10") if last == "text_span" else ("2026-10",) if figures == 1 else ("2026-09", "2026-10")
    others = () if last == "data_one" else (("offense-types.csv", 40), ("call-kinds.csv", 12), ("waits.csv", 3))
    again = corrections.Moved("2026-09", corrections.KIND, "78216", "Fight", True, WAS, NOW)
    return corrections.Entry(day="2026-12-03", replaced="2026-11-29", offenses=figures, calls=0, months=tuple(several) if figures else (), others=others,
                             verdicts=(MOVED,) if last == "verdicts_one" else (MOVED, again), data="2026-12-03.csv")


def of_the_log(w: sentences.Words, key: str) -> str:
    """One line of a corrections entry, as the site's own code says it of a made-up pull."""
    if key == "corrections.city.verdict":
        return sentences.moved_verdict(w, MOVED).text
    line = sentences.correction(w, a_pull(key))[key.rpartition(".")[2].partition("_")[0]]
    if line.key != key:
        raise ValueError(f"the made-up pull for {key} is said as {line.key}")
    return line.text


def cited(w: sentences.Words, page: str) -> str:
    """How to cite a made-up page of one kind, as the site's own code says it."""
    return sentences.cite(w, page, f"{SITE}/{CITED[page]}", THIS, "78216", w.call("Fight")["label"])


def of_a_page(w: sentences.Words, key: str, made: dict) -> dict:
    """The made-up figures of the strings of the site's own pages, their copies as text and the index for agents."""
    copy, entry, status = w.raw("ui.copy"), w.raw("ui.corrections.entry"), w.raw("ui.brief.status")
    side = lambda label, reading: copy["side"].format(label=label, count=w.number(reading.count), status=status[reading.status],
                                                     usual=w.raw("usual.range").format(low=w.number(reading.usual_low), high=w.number(reading.usual_high)))
    more = {"address": f"{SITE}/methods", "cite": cited(w, "methods"), "label": w.raw("ui.methods.check.receipt"),
            "term": w.raw("ui.methods.judged.inside.term"), "text": w.raw("ui.methods.judged.inside.text"), "zip": "78235", "area": w.area(["SOUTH"]),
            "offenses": w.raw("brief.reported.offenses.other").format(count=w.number(82)),
            "note": w.raw("front.row.inside.range").format(low=w.number(22), high=w.number(62)),
            "says": w.offense("Larceny/Theft Offenses")["label"], "city": "Larceny/Theft Offenses", "status": w.raw("ui.brief.status.low"),
            "number": 1, "question": w.raw("ui.questions.official.question"), "who": "78201", "what": sentences.moved_verdict(w, MOVED).text,
            "published": side(entry["published"], WAS), "now": side(entry["now"], NOW), "month": w.month_year(THIS),
            "first": w.month_year("2024-02"), "newest": w.month_year(THIS), "title": w.raw("ui.copy.title.methods")}
    if key == "ui.copy.brief":
        more["address"] = f"{SITE}/78235/2026-10"
    if key == "ui.copy.link":
        more["address"] = f"{SITE}/78216/2026-10/offenses"
    if key == "ui.copy.counted_few":                            # a zip too few to judge: its count and its usual range, no sentence
        more.update(offenses=w.raw("brief.reported.offenses.other").format(count=w.number(3)), note=w.raw("usual.range").format(low=w.number(1), high=w.number(9)))
    if key == "ui.copy.example":
        more["zip"] = "78216"
    if key == "ui.copy.side":                                   # one side of a reading that changed: what was published
        more.update(label=entry["published"], count=w.number(WAS.count), status=status[WAS.status],
                    usual=w.raw("usual.range").format(low=w.number(WAS.usual_low), high=w.number(WAS.usual_high)))
    if key == "ui.about.touch.write":
        more["address"] = "contact@sazips.com"
    if key == "ui.index.parts":                                 # the parts of an address stand for themselves
        more.update(month="{month}", zip="{zip}", kind="{kind}", example="2026-10", said=w.month_year(THIS))
    if key == "ui.index.item":
        more["text"] = w.raw("ui.index.briefs")
    if key == "ui.index.pattern":
        more.update(address="{month}/zips", what=w.raw("ui.index.page.zips"))
    if key == "ui.index.link":
        more["address"] = f"{SITE}/methods.txt"
    return more


# A string a figure is not simply set into: the site says it through its own code, so it is read back as that says it.
SAID = {
    "dates.day": lambda w: w.day("2026-10-31"),
    "dates.month": lambda w: w.month_year(THIS),
    "dates.month_short": lambda w: w.month_year(THIS, short=True),
    "dates.span_year": lambda w: w.days(LAST, THIS),
    "dates.span": lambda w: w.days("2025-12", "2026-01"),
    "lists.comma": lambda w: w.listed(["78209", "78231", "78259"]),
    "lists.last": lambda w: w.listed(["78216", "78240"]),
    "areas.one": lambda w: w.area(["PRUE"]),
    "areas.two": lambda w: w.area(["PRUE", "NORTH"]),
    "fractions.about": lambda w: w.fraction(Fraction(7, 10), w.raw("things.calls")),
    "card.picture": sentences.card_picture,
    "card.title.front": lambda w: sentences.card_front(w, THIS, figures(w)["headline"]).text,
    "brief.city.seconds.other": lambda w: w.raw("brief.city.seconds.other").format(count=12),
    "brief.city.minutes.other": lambda w: w.raw("brief.city.minutes.other").format(count=w.count(4)),
}
BESIDE = {"change.from.down": 21, "change.from.up": 28}     # the count a change stands beside, where it is not the frame's usual 228


def said(w: sentences.Words, key: str, value: str) -> str:
    """One string as the site says it, with made-up figures."""
    if key in SAID:
        return SAID[key](w)
    if key.startswith("corrections.city."):
        return of_the_log(w, key)
    if key.startswith("data.cite."):
        return cited(w, key.removeprefix("data.cite."))
    if key.startswith("areas.names."):
        return w.area([key.rpartition(".")[2]])
    return value.format(**figures(w, key))


def framed(w: sentences.Words, key: str, text: str) -> str | None:
    """A part of a sentence inside a sentence, for the parts that have one to stand in. None for the rest, and for
    words that have no such sentence: the English ones, where it only stands in the Spanish file."""
    made = figures(w, key)
    card = lambda counted, reading: w.raw("card.title.brief").format(zip=made["zip"], month=w.month_year(THIS), counted=counted, reading=reading)
    if key.startswith("card.counted."):     # each count beside a reading it could carry
        last = key.rpartition(".")[2]
        reading = w.raw("card.reading.none.above") if last == "call" else w.raw("card.reading.inside").format(low=w.number(0), high=w.number(3)) \
            if last in ("none", "one") else w.raw("card.reading.above").format(**made)
        return card(text, reading)
    if key.startswith("card.reading."):
        return card(made["counted"], text)
    if key == "card.title.city":            # as the title of the whole city's receipt names it
        city = {name: w.number(number) for name, number in numbers("front.city.low").items()}
        return w.raw("card.title.receipt").format(who=text, month=w.month_year(THIS), counted=w.raw("card.counted.other").format(**city),
                                                  reading=w.raw("card.reading.low").format(**city))
    if key.startswith("brief.kinds.item.told."):        # after words that have said it is unusually high or low
        side = "low" if key.endswith("low") else "high"
        return w.raw("brief.kinds.out_flagged").format(Outside=sentences.capital(w.count(4)), flagged=w.raw(f"brief.kinds.flagged.one_{side}").format(items=text))
    if key.startswith("brief.kinds.item."):
        return w.raw("brief.kinds.out_one").format(items=text)
    if key.startswith("brief.kinds.flagged."):
        return w.raw("brief.kinds.out_flagged").format(Outside=sentences.capital(w.count(5)), flagged=text)
    if key.startswith("brief.kinds.rest."):
        first = w.raw("brief.kinds.flagged.one_high").format(items=figures(w, "brief.kinds.flagged.one_high")["items"])
        return w.raw("brief.kinds.out_flagged_rest").format(Outside=sentences.capital(w.count(4)), flagged=first, rest=text)
    if key.startswith("brief.reported.offenses."):
        return w.raw("brief.reported.alt_inside").format(first=made["first"], last=made["last"], offenses=text, low=w.number(0), high=w.number(19))
    if key.startswith("brief.chart.calls."):
        return w.raw("brief.chart.alt_inside").format(first=made["first"], last=made["last"], calls=text, low=w.number(0), high=w.number(19))
    if key.startswith("brief.city.seconds."):
        return w.raw("brief.city.same_shorter").format(seconds=text)
    if key.startswith("brief.city.minutes."):
        return w.raw("brief.city.longer").format(minutes=text)
    if key.startswith("brief.map.rest."):
        return w.raw("brief.map.caption.part").format(zip="78213", percent=70, rest=text)
    if key.startswith("receipt.types.named."):          # as the subject of the sentence that names a type
        several = w.offense(NAMED[key.rpartition(".")[2]]).get("plural")
        return w.raw("receipt.types.outside.low." + ("other" if several else "one")).format(Types=sentences.capital(text), month=w.month(THIS))
    try:
        frames = w.raw("readback")
    except KeyError:
        return None
    if key in ("brief.types.down", "brief.types.up", "brief.types.level", "brief.types.before", "brief.types.none_before"):
        return frames["beside"].format(change=text)
    if key.startswith("change."):
        return frames["change"].format(count=w.number(BESIDE.get(key, 228)), change=text, city="")
    if key.startswith("city_change."):
        return frames["change"].format(count=w.number(228), change=figures(w)["change"], city=text)
    if key.startswith("fractions."):
        return frames["fraction"].format(Fraction=sentences.capital(text))
    if key.startswith("usual."):
        return frames["usual"].format(count=made["count"], usual=text)
    if key.startswith("areas."):
        return frames["area"].format(area=text)
    return None


def each_way(w: sentences.Words, key: str, index: int, word: str) -> list:
    """How one word of a list is read back: (how, text) for each way. A short month is read only as an axis writes
    it, with its year: alone, "mar" is the sea."""
    if key == "numbers.words":
        return [(ALONE, word)] + ([(FRAMED, w.raw("front.rest.quiet.other").format(inside=word))] if index > 1 else [])
    if key == "months.names":
        return [(ALONE, word), (FRAMED, w.day(f"2026-{index + 1:02d}-05"))]
    if key == "months.short.names":
        return [(FRAMED, w.month_year(f"2026-{index + 1:02d}", short=True))]
    if key == "brief.hours.said":
        return [(ALONE, word), (FRAMED, w.raw("brief.hours.one").format(slowest=word, minutes=55))]
    return [(ALONE, word)]


def examples(spanish: dict, english: dict, both: bool = True) -> tuple:
    """The most recent real use of each sentence over the pinned counts, in Spanish and, when asked, in English."""
    return catalogue.examples(words(spanish, english)), catalogue.examples(sentences.Words(english)) if both else {}


def texts(spanish: dict, english: dict, found: tuple | None = None) -> list:
    """Every string the file's parts hold, filled each way it is read back, in the file's order."""
    ours, theirs = found or examples(spanish, english)
    es, en, prefixes = words(spanish, english), sentences.Words(english), held(spanish)
    out = []

    def add(key, how, where, text, english_text):
        if not whole(text):
            raise ValueError(f"{key} leans on a string the Spanish file does not hold yet: {text}")
        out.append(Text(key, how, where, text, english_text))

    for key, value in strings(spanish):
        if not key.startswith(prefixes) or key.startswith(APART):
            continue
        if isinstance(value, list):
            for index, word in enumerate(value):
                ways, english_ways = each_way(es, key, index, word), each_way(en, key, index, en.raw(key)[index])
                for (how, text), (_, english_text) in zip(ways, english_ways):
                    add(f"{key}[{index}]", how, "", text, english_text)
            continue
        if key in ours:
            where, text = ours[key]
            add(key, EXAMPLE, where, text, theirs[key][1] if key in theirs and theirs[key][0] == where else None)
            continue
        text, english_text = said(es, key, value), said(en, key, en.raw(key))
        add(key, MADE_UP if fields(value) else ALONE, "", text, english_text)
        inside = framed(es, key, text)
        if inside is not None:
            add(key, FRAMED, "", inside, framed(en, key, english_text))
    return out


def tried(spanish: dict) -> list:
    """What was tried for a string and dropped after it was read back: (key, Spanish text)."""
    return [(key, text) for key, dropped in spanish.get("tried", {}).items() for text in dropped]


def spanish_texts(spanish: dict, english: dict | None = None, found: tuple | None = None) -> list:
    """Every Spanish text the sentences are read back as, once, in the file's order, with what was tried and dropped."""
    english = english if english is not None else toml(ENGLISH)
    found = found or examples(spanish, english, both=False)
    return list(dict.fromkeys([text.spanish for text in texts(spanish, english, found)] + [text for _, text in tried(spanish)]))


# ------------------------------------------------------------------ the page

def readings(path: Path = READINGS) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def back(text: str, read: dict) -> str:
    return f"\"{cell(read[text]['en'])}\"" if text in read else UNREAD


def plain(text: str) -> str:
    """A text with its capitals and its marks taken off, to ask whether two say the same words."""
    return " ".join("".join(letter.lower() if letter.isalnum() else " " for letter in text.replace("'", "").replace("\u2019", "")).split())


def same(text: Text, read: dict) -> bool:
    """Whether Google's English is the site's own English for the string, word for word."""
    return text.english is not None and text.spanish in read and plain(read[text.spanish]["en"]) == plain(text.english)


def table_of(key: str) -> str:
    return key.partition("[")[0] if "[" in key else key.rpartition(".")[0]


def page(spanish: dict, english: dict, read: dict, found: tuple | None = None) -> str:
    every = texts(spanish, english, found)
    done = [text for text in every if text.spanish in read]
    parts = spanish.get("part", [])
    lines = ["# The site's sentences in Spanish", ""]
    if not parts:
        return "\n".join(lines + ["None is written yet.", ""])
    lines += ["The Spanish strings file is written a part at a time, and each part is the owner's to approve.", ""]
    for part in parts:
        state = f"approved by the owner, {part['approved_on']}" if "approved_on" in part else "proposed, not approved"
        count = sum(len(value) if isinstance(value, list) else 1 for key, value in strings(spanish)      # a list's words are counted one by one
                    if key.startswith(tuple(part["holds"])) and not key.startswith(APART))
        lines += [f"- **{part['name']}:** {state}. {count} strings."]
    lines += ["", f"**Read back.** {len(done)} of the {len(every)} Spanish texts here have been read back into English by Google's Cloud Translation. "
              f"{sum(1 for text in done if same(text, read))} came back as the site's own English, word for word."
              if done else f"**Not read back yet:** none of the {len(every)} Spanish texts here has been read back into English.", ""]
    lines += ["How to read a row:", "",
              "- **English** is the site's English string, filled. **Spanish** is the Spanish string, filled the same way. **Read back** is "
              "Google's English for the Spanish, word for word as it gave it.",
              f"- \"{EXAMPLE}\" is the most recent real use of the sentence over the counts pinned for the tests, and says where. \"{MADE_UP}\" is a "
              "sentence those counts have not needed yet, filled with made-up figures.",
              f"- \"{FRAMED}\" is a part of a sentence set inside one, because a word alone can come back as another sense of itself. Where the "
              "English is a dash, the sentence stands only in the Spanish file, to read the part back, and no page shows it.",
              "- This page is written by `python -m sazips.spanish` from `sazips/strings/es.toml`, `sazips/strings/en.toml` and "
              "`sazips/strings/readback.json`. To change a sentence, change the first and run that.", ""]
    for part in parts:
        lines += [f"## {part['name']}" + ("" if "approved_on" in part else " (proposed)"), ""]
        mine, last = [text for text in every if text.key.startswith(tuple(part["holds"]))], None
        for text in mine:
            if table_of(text.key) != last:
                last = table_of(text.key)
                lines += [*([""] if lines[-1] else []), f"### `{last}`", "", "| String | English | Spanish | Read back |", "| --- | --- | --- | --- |"]
            name = text.key[len(last):].lstrip(".")
            how = f"{text.how}: {text.where}" if text.where else text.how
            lines += [f"| `{name}`, {how} | {cell(text.english) if text.english is not None else '-'} | {cell(text.spanish)} | {back(text.spanish, read)} |"]
        lines += [""]
    dropped = tried(spanish)
    if dropped:
        # What the string says now, in the form nearest what was tried: alone, or in its place.
        now = lambda key, was: max((text.spanish for text in every if text.key == key), key=lambda text: difflib.SequenceMatcher(None, text, was).ratio(), default="")
        lines += ["## Reworked after reading back", "", "A sentence that did not come back meaning the same thing was changed. What was tried is kept "
                  "here, with what it read back as.", "", "| String | Tried | Read back | Now |", "| --- | --- | --- | --- |"]
        lines += [f"| `{key}` | {cell(text)} | {back(text, read)} | {cell(now(key, text))} |" for key, text in dropped]
        lines += [""]
    return "\n".join(lines)


def main() -> int:
    sys.stdout.write(page(load(), toml(ENGLISH), readings()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
