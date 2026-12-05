"""Write docs/glossary-es.md: the Spanish glossary, with what a second system read each Spanish text back as.

    python -m sazips.glossary > docs/glossary-es.md

The words are in `sazips/strings/glossary.toml`: the fixed terms and the words every page leans on, each with one
Spanish form, and the choices that are the owner's. The readings are in `sazips/strings/readback.json`, which
`sazips.readback` holds to the record Google's answers are kept in. This module lays the two out and words nothing:
a test keeps docs/glossary-es.md in step with both files. Every Spanish word in the glossary is the owner's to
approve: until `approved` is true there the page says it is a draft, and after that it gives the day he approved it.
A choice or a group added since carries `open = true` until he has approved it too, and the page marks it as proposed.
Once he has, it carries the day instead, `approved_on`, and the page gives it.

The standard library only.
"""

from __future__ import annotations

import datetime
import json
import sys
import tomllib
from pathlib import Path

STRINGS = Path(__file__).parent / "strings"
GLOSSARY, READINGS = STRINGS / "glossary.toml", STRINGS / "readback.json"
UNREAD = "not read yet"


def load(path: Path = GLOSSARY) -> dict:
    """The glossary, refused when an entry lacks a part: a page that quietly drops a word would hide it from review."""
    with open(path, "rb") as handle:
        found = tomllib.load(handle)
    for choice in found.get("choice", []):
        need(choice, ("en", "es", "use", "differs"), path)
        for other in choice.get("other", []):
            need(other, ("es", "use"), path)
        if not choice.get("other"):
            raise ValueError(f"{path}: the choice for {choice['en']!r} names no other way to say it")
    seen = set()
    for group in found.get("group", []):
        need(group, ("name",), path)
        for term in group.get("term", []):
            need(term, ("en", "es", "gloss"), path)
            tried = term.get("tried", [])
            if not (isinstance(tried, list) and all(isinstance(form, str) and form.strip() for form in tried)) or term["es"] in tried:
                raise ValueError(f"{path}: what was tried for {term['en']!r} is not a list of other Spanish forms")
            if term["en"] in seen:
                raise ValueError(f"{path}: {term['en']!r} is listed twice, and a term has one Spanish form")
            seen.add(term["en"])
    for choice in found.get("choice", []):
        if "term" in choice and choice["term"] not in seen:
            raise ValueError(f"{path}: the choice for {choice['en']!r} names a term the glossary does not list")
    days = [found.get("approved_on")] if found.get("approved") else []
    for entry in (*found.get("choice", []), *found.get("group", [])):
        if "approved_on" in entry:
            if entry.get("open") or not found.get("approved"):
                raise ValueError(f"{path}: {entry.get('en') or entry['name']!r} gives a day it was approved, and is open or in a draft")
            days.append(entry["approved_on"])
    for day in days:
        try:
            datetime.date.fromisoformat(day)
        except (TypeError, ValueError):
            raise ValueError(f"{path}: the day something was approved is written as approved_on, a year, a month and a day") from None
    return found


def need(entry: dict, keys: tuple, path: Path) -> None:
    for key in keys:
        if not (isinstance(entry.get(key), str) and entry[key].strip()):
            raise ValueError(f"{path}: an entry has no {key!r}: {entry}")


def still_open(glossary: dict) -> list[str]:
    """What an approved glossary holds that the owner has not approved yet: the choices and groups marked open."""
    return [entry.get("en") or entry["name"] for entry in (*glossary.get("choice", []), *glossary.get("group", [])) if entry.get("open")]


def terms(glossary: dict) -> dict:
    """Each term's Spanish, by its English."""
    return {term["en"]: term["es"] for group in glossary.get("group", []) for term in group.get("term", [])}


def spanish(glossary: dict) -> list[str]:
    """Every Spanish text in the glossary, once, in its order: the ways proposed, the other ways, the sentences that
    use them, and each form that was tried and dropped after it was read back. This is what is read back."""
    found = []
    for choice in glossary.get("choice", []):
        for way in (choice, *choice.get("other", [])):
            found += [way["es"], way["use"]]
    for group in glossary.get("group", []):
        for term in group.get("term", []):
            found += [term["es"]] + ([term["use"]] if "use" in term else []) + term.get("tried", [])
    return list(dict.fromkeys(found))


def readings(path: Path = READINGS) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def back(text: str, read: dict) -> str:
    """What Google read a Spanish text back as, in quotes, or that it has not been read."""
    return f"\"{cell(read[text]['en'])}\"" if text in read else UNREAD


def page(glossary: dict, read: dict) -> str:
    texts = spanish(glossary)
    done = [text for text in texts if text in read]
    days = sorted({read[text]["read"] for text in done})
    lines = ["# Spanish glossary", ""]
    approved = bool(glossary.get("approved"))
    waiting = still_open(glossary) if approved else []
    lines += [f"**Approved by the owner, {glossary['approved_on']}.** He chose among the ways listed under \"The owner's choices\" and approved "
              "the rest as written. A new or changed word is his to approve." if approved else
              "**A draft, not approved.** Every Spanish word here is a proposal, and each is the owner's to approve.", ""]
    later = sorted({entry["approved_on"] for entry in (*glossary.get("choice", []), *glossary.get("group", [])) if "approved_on" in entry})
    if later:
        lines += [f"**Added since, and approved by him:** each choice and each group below that gives a day of its own ({', '.join(later)}).", ""]
    if waiting:
        lines += [f"**Added since, and not approved:** {len(waiting)} marked \"proposed\" below. Each is the owner's to approve.", ""]
    if not done:
        lines += [f"**Not read back yet.** None of the {len(texts)} Spanish texts here has been read back into English by a second "
                  "system. The English beside each Spanish word under \"Writer's gloss\" is the writer's own, which is not an "
                  "independent reading."]
    else:
        when = days[0] if len(days) == 1 else f"{days[0]} to {days[-1]}"
        lines += [f"**Read back.** {len(done)} of the {len(texts)} Spanish texts here were read back into English by Google's Cloud "
                  f"Translation ({when}). \"Read back\" is Google's English for the Spanish, word for word as it gave it. "
                  "\"Writer's gloss\" is the writer's own English, which is not an independent reading."]
    lines += ["", "This page is written by `python -m sazips.glossary` from `sazips/strings/glossary.toml` and "
              "`sazips/strings/readback.json`. To change a word, change the first and run that.", ""]

    lines += ["## How the words were picked", ""] + [f"- {item}" for item in glossary["page"]["picked"]] + [""]

    lines += ["## The owner's choices" if approved else "## Choices that are the owner's", ""]
    for number, choice in enumerate(glossary.get("choice", []), 1):
        made = approved and not choice.get("open")
        lines += [f"### {number}. {choice['en']}" + (" (proposed)" if approved and not made else f" (chosen {choice['approved_on']})" if "approved_on" in choice else ""), "",
                  "| | Spanish | Read back | In a sentence | Read back |", "| --- | --- | --- | --- | --- |"]
        for label, way in [("Chosen" if made else "Proposed", choice)] + [("Not chosen" if made else "Other", other) for other in choice["other"]]:
            lines += [f"| {label} | {cell(way['es'])} | {back(way['es'], read)} | {cell(way['use'])} | {back(way['use'], read)} |"]
        lines += ["", choice["differs"], ""]
    lines += [glossary["page"]["follows"], ""]

    for group in glossary.get("group", []):
        lines += [f"## {group['name']}" + (" (proposed)" if approved and group.get("open") else f" (approved {group['approved_on']})" if "approved_on" in group else ""), "",
                  "| English | Spanish | Writer's gloss | Read back | In a sentence | Read back |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for term in group.get("term", []):
            use = term.get("use")
            lines += [f"| {cell(term['en'])} | {cell(term['es'])} | {cell(term['gloss'])} | {back(term['es'], read)} | "
                      f"{cell(use) if use else ''} | {back(use, read) if use else ''} |"]
        lines += [""] + ([group["note"], ""] if group.get("note") else [])

    reworked = [(term, form) for group in glossary.get("group", []) for term in group.get("term", []) for form in term.get("tried", [])]
    if reworked:
        lines += ["## Reworked after reading back", "", "A word that did not come back meaning the same thing was changed. What was tried is kept here, "
                  "with what it read back as.", "", "| English | Tried | Read back | Now | Read back |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {cell(term['en'])} | {cell(form)} | {back(form, read)} | {cell(term['es'])} | {back(term['es'], read)} |" for term, form in reworked]
        lines += [""]

    lines += ["## What the Spanish sentences must carry", ""] + [f"- {item}" for item in glossary["page"]["carry"]] + [""]
    lines += ["## Not in this glossary", ""] + [f"- {item}" for item in glossary["page"]["later"]]
    return "\n".join(lines) + "\n"


def main() -> int:
    sys.stdout.write(page(load(), readings()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
