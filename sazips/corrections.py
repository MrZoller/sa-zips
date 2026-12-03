"""What the corrections log says, gathered from the revision notes. It words nothing.

Each monthly pull that replaces a published one leaves a note under `published/revisions/`: `<day>.json`, the summary
of the comparison of the two pulls (sazips/compare.py), and beside it `<day>.csv`, every count that differs. The
proposal writes both (sazips/monthly.py), and only a pull request the owner merges puts them there. The log gets one
entry a note, newest first.

What an entry counts is the owner's choice of December 2, 2026. Its headline counts the published figures that moved,
and a figure is one zip's count for one month, of offenses reported or of calls. Every other count that differs, by type
of offense, kind of call, wait and the rest, is counted beside them in a line of its own, so that nothing the site
shows can change without a line in the log. The file beside the note lists them all.

The standard library only.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

# A zip's count for a month: the two tables whose changed counts are an entry's figures.
OFFENSES, CALLS = "offenses.csv", "calls.csv"
# The measures the rule judges, as the comparison names each in a note (sazips/compare.py). A test holds the two alike.
CRIME, CALLED, TYPE, KIND = "reported crime", "calls", "type of offense", "kind of call"
# Every other table an edition is read from, in the order the log names them.
OTHERS = ("offense-types.csv", "reports.csv", "offense-groups.csv", "call-kinds.csv", "areas.csv", "waits.csv", "outcomes.csv", "starts.csv")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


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
        if not DAY.fullmatch(made.day) or path.stem != made.day:
            raise LogError(f"{path} is named for {path.stem} and records the pull of {made.day}: a note is named for the day of its pull")
        entries.append(made)
    return sorted(entries, key=lambda e: e.day, reverse=True)
