"""What the corrections log says, gathered from the revision notes. It words nothing.

Each monthly pull that replaces a published one leaves a note under `published/revisions/`: `<day>.json`, the summary
of the comparison of the two pulls (sazips/compare.py), and beside it `<day>.csv`, every count that differs. The
proposal writes both (sazips/monthly.py), and only a pull request the owner merges puts them there. The log gets one
entry a note, newest first.

What an entry counts is the owner's choice of December 2, 2026. Its headline counts the published figures that moved,
and a figure is one zip's count for one month, of offenses reported or of calls. Every other count that differs, by type
of offense, kind of call, wait and the rest, is counted beside them in a line of its own, so that nothing the site
shows can change without a line in the log. The file beside the note lists them all.

The log has two more kinds of entry, and those are written by hand: a correction, when the site got something wrong
and fixed it, and a rule change, when a rule on the methods page changed. Each is a file under `published/entries/`,
`<day>-<a few words>.toml`, and only a pull request the owner merges puts one there. Its words are its own, written
for that one entry in each language the site is built in, and the owner approves them by merging. Nothing words one
when the site is built. It speaks of the site, its mistake or its rule, and never of why a count moved.

The standard library only.
"""

import datetime
import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

# A zip's count for a month: the two tables whose changed counts are an entry's figures.
OFFENSES, CALLS = "offenses.csv", "calls.csv"
# The measures the rule judges, as the comparison names each in a note (sazips/compare.py). A test holds the two alike.
CRIME, CALLED, TYPE, KIND = "reported crime", "calls", "type of offense", "kind of call"
# Every other table an edition is read from, in the order the log names them.
OTHERS = ("offense-types.csv", "reports.csv", "offense-groups.csv", "call-kinds.csv", "areas.csv", "waits.csv", "outcomes.csv", "starts.csv")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
# The two kinds of entry written by hand. A city revision is a monthly pull's, and its note is the comparison's.
CORRECTION, RULE = "correction", "rule"
# A file of one: the day, then a few words that tell it from another of the same day.
NAMED = re.compile(r"(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*")
# A page of the site an entry links, as its address from the top of the site: "methods", "78216/2026-10/offenses".
PAGE = re.compile(r"[a-z0-9]+(?:[/-][a-z0-9]+)*")
LANGUAGE = re.compile(r"[a-z]{2}")


def is_day(text) -> bool:
    """Whether `text` is a day of the calendar, written YYYY-MM-DD. The shape alone lets through February 31 and a
    thirteenth month: the page would print the first as written and stop on the second."""
    if not isinstance(text, str) or not DAY.fullmatch(text):
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


class LogError(Exception):
    """A revision note cannot be read as one, so the log cannot say what it holds."""


@dataclass(frozen=True)
class Reading:
    """What the rule said of one measure in one edition, as a note records it."""
    status: str
    count: int
    usual_low: int
    usual_high: int


@dataclass(frozen=True)
class Moved:
    """One verdict that is not what was published."""
    month: str          # the edition
    measure: str        # as the comparison names it: "reported crime", "calls", "type of offense", "kind of call"
    zip_code: str       # "" for the city
    name: str           # the city's name for the type or kind, "" otherwise
    flag: bool          # whether a flag came or went
    before: Reading
    after: Reading


@dataclass(frozen=True)
class Entry:
    """One pull set beside the pull it replaced."""
    day: str            # the day of the pull, YYYY-MM-DD
    replaced: str       # the day of the pull the site was built from before it
    offenses: int       # monthly counts of offenses reported that differ, a zip's each
    calls: int          # and of calls
    months: tuple       # the months those counts are for, oldest first
    others: tuple       # (table, counts that differ) for every other table with one, in the order of OTHERS
    verdicts: tuple     # every Moved, flags first, as the comparison ordered them
    data: str | None    # the name of the file that lists every count that differs, when the note has one beside it

    @property
    def figures(self) -> int:
        return self.offenses + self.calls

    @property
    def detail(self) -> int:
        return sum(changed for _, changed in self.others)

    @property
    def total(self) -> int:
        return self.figures + self.detail


@dataclass(frozen=True)
class Side:
    """One of the two things an entry written by hand sets side by side: a figure and what it counts, or a sentence."""
    figure: str         # "" when the side is a sentence
    unit: str
    said: str           # "" when the side is a figure


@dataclass(frozen=True)
class Link:
    """A page of the site an entry written by hand points to."""
    label: str
    page: str           # its address from the top of the site


@dataclass(frozen=True)
class Written:
    """One entry written by hand: a correction of the site's own, or a change to a rule."""
    day: str            # the day it was fixed, or the day the rule changed, YYYY-MM-DD
    kind: str           # CORRECTION or RULE
    headline: str
    sides: tuple        # none, or two Sides of one form: what was published, or the rule before, and what stands now
    text: str
    credit: str         # who found it, as the entry says it: "" when it says nothing
    links: tuple        # every Link, in the entry's order


def written_entry(note: dict, language: str = "en") -> Written:
    """The entry a file written by hand makes, in one language. A file that is not what such a file is, is refused and
    not read in part: a key it should not have is as likely a word mistyped as a word too many, and either way a
    reader would be shown less than the owner approved."""
    def words(value, what: str) -> str:
        if not isinstance(value, str) or not value.strip() or value != value.strip() or "\n" in value:
            raise LogError(f"{what} must be words on one line, with no space before or after")
        return value

    def only(table, allowed: set, what: str) -> dict:
        if not isinstance(table, dict):
            raise LogError(f"{what} must be a table")
        strange = sorted(set(table) - allowed)
        if strange:
            raise LogError(f"{what} has a key the log does not know: {', '.join(strange)}")
        return table

    def side(table, what: str) -> Side:
        table = only(table, {"figure", "unit", "said"}, what)
        if set(table) == {"said"}:
            return Side("", "", words(table["said"], f"{what}.said"))
        if set(table) == {"figure", "unit"}:
            return Side(words(table["figure"], f"{what}.figure"), words(table["unit"], f"{what}.unit"), "")
        raise LogError(f"{what} must be a figure with its unit, or a sentence under `said`")

    if not isinstance(note, dict):
        raise LogError("the file must be a table")
    languages = {key for key, value in note.items() if isinstance(value, dict) and LANGUAGE.fullmatch(key)}
    only(note, {"kind", "day"} | languages, "the file")
    kind, day = note.get("kind"), note.get("day")
    if kind not in (CORRECTION, RULE):
        raise LogError(f'`kind` must be "{CORRECTION}" or "{RULE}"')
    if not is_day(day):
        raise LogError("`day` must be a day of the calendar, written YYYY-MM-DD")
    if language not in languages:
        raise LogError(f"the entry has no words in this language: [{language}]")
    said = only(note[language], {"headline", "text", "credit", "before", "now", "links"}, f"[{language}]")
    for key in ("headline", "text"):
        if key not in said:
            raise LogError(f"[{language}] has no `{key}`")
    if ("before" in said) != ("now" in said):
        raise LogError(f"[{language}] sets one side with no other: `before` and `now` go together")
    sides = (side(said["before"], f"[{language}].before"), side(said["now"], f"[{language}].now")) if "before" in said else ()
    if sides and bool(sides[0].said) != bool(sides[1].said):
        raise LogError(f"[{language}] sets a figure beside a sentence: `before` and `now` take one form")
    links = said.get("links", [])
    if not isinstance(links, list):
        raise LogError(f"[{language}].links must be a list")
    found = []
    for number, link in enumerate(links, 1):
        link = only(link, {"label", "page"}, f"[{language}].links, link {number}")
        if set(link) != {"label", "page"}:
            raise LogError(f"[{language}].links, link {number} needs a `label` and a `page`")
        if not isinstance(link["page"], str) or not PAGE.fullmatch(link["page"]):
            raise LogError(f"[{language}].links, link {number}: `page` must be a page's address from the top of the site, such as \"methods\"")
        found.append(Link(words(link["label"], f"[{language}].links, link {number}, `label`"), link["page"]))
    return Written(day=day, kind=kind, headline=words(said["headline"], f"[{language}].headline"), sides=sides,
                   text=words(said["text"], f"[{language}].text"),
                   credit=words(said["credit"], f"[{language}].credit") if "credit" in said else "", links=tuple(found))


def written(folder, language: str = "en") -> list:
    """Every entry written by hand under `folder`, newest first, in one language. No folder, or an empty one, is none."""
    folder = Path(folder)
    entries = []
    for path in sorted(folder.glob("*.toml")) if folder.is_dir() else []:
        try:
            note = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise LogError(f"{path} cannot be read as an entry: {error}") from None
        try:
            made = written_entry(note, language)
        except LogError as error:
            raise LogError(f"{path}: {error}") from None
        named = NAMED.fullmatch(path.stem)
        if not named or named.group(1) != made.day:
            raise LogError(f"{path} is for {made.day}: an entry's file is named for its day and a few words, as in {made.day}-what-changed.toml")
        entries.append(made)
    return sorted(entries, key=lambda e: e.day, reverse=True)


def entry(note: dict, data: str | None = None) -> Entry:
    """The entry a revision note makes. A note that does not hold what a note holds is refused, not read in part."""
    try:
        tables = note["tables"]
        unknown = sorted(set(tables) - {OFFENSES, CALLS, *OTHERS})
        if unknown:     # a table this log has no name for would be counted nowhere a reader could see
            raise LogError(f"the note counts a table the log has no name for: {', '.join(unknown)}")
        changed = lambda name: int(tables[name]["changed"]) if name in tables else 0
        reading = lambda r: Reading(r["status"], int(r["count"]), int(r["usual_low"]), int(r["usual_high"]))
        months = sorted({month for name in (OFFENSES, CALLS) if name in tables for month in tables[name]["months"]})
        strange = sorted({v["measure"] for v in note["verdicts"]} - {CRIME, CALLED, TYPE, KIND})
        if strange:
            raise LogError(f"the note judges a measure the log has no name for: {', '.join(strange)}")
        return Entry(
            day=note["newer"]["pulled"], replaced=note["older"]["pulled"], offenses=changed(OFFENSES), calls=changed(CALLS), months=tuple(months),
            others=tuple((name, changed(name)) for name in OTHERS if changed(name)),
            verdicts=tuple(Moved(v["month"], v["measure"], v["zip"], v["name"], bool(v["flag"]), reading(v["before"]), reading(v["after"]))
                           for v in note["verdicts"]),
            data=data)
    except (KeyError, TypeError, ValueError) as error:
        raise LogError(f"the note does not hold what a revision note holds ({type(error).__name__}: {error})") from None


def read(folder) -> list:
    """Every entry the notes under `folder` make, newest first. No folder, or an empty one, is a log with no entry."""
    folder = Path(folder)
    entries = []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            note = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise LogError(f"{path} cannot be read as a revision note: {error}") from None
        try:
            made = entry(note, path.with_suffix(".csv").name if path.with_suffix(".csv").is_file() else None)
        except LogError as error:
            raise LogError(f"{path}: {error}") from None
        if not is_day(made.day) or path.stem != made.day:
            raise LogError(f"{path} is named for {path.stem} and records the pull of {made.day}: a note is named for the day of its pull")
        entries.append(made)
    return sorted(entries, key=lambda e: e.day, reverse=True)
