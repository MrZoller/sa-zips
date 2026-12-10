"""The plain names in Spanish, and docs/names-es.md, the page that lists them.

    python -m sazips.names > docs/names-es.md

`sazips/strings/es.toml` holds the Spanish name of each type of offense and each kind of call the site names in
English, under the city's own name for it. This module reads them, gives every Spanish text that is read back into
English (`sazips.readback`), and writes the page that sets each name beside its English and beside what Google read
it back as. It words nothing: a test keeps the page in step with the two strings files and the readings.

A name is read back three ways, because a name alone can come back as another sense of the word: as its label, as a
count of one, and inside a sentence. The two sentences that do that are under `readback` in the Spanish file, and
no page shows them.

Each name is the owner's to approve, as each English name was. The standard library only.
"""

from __future__ import annotations

import datetime
import json
import sys
import tomllib
from pathlib import Path

from .sentences import UNCONFIRMED

STRINGS = Path(__file__).parent / "strings"
SPANISH, ENGLISH, READINGS = STRINGS / "es.toml", STRINGS / "en.toml", STRINGS / "readback.json"
UNREAD = "not read yet"
ONE, MANY = 1, 11          # the counts a kind of call is read back with


def toml(path: Path) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def load(path: Path | None = None, english: Path | None = None) -> dict:
    """The Spanish file, refused unless it names what the English file names and nothing else, each with its parts."""
    path = path or SPANISH
    spanish, source = toml(path), toml(english or ENGLISH)["names"]
    names = spanish.get("names", {})
    for group in ("offenses", "calls"):
        ours, theirs = list(names.get(group, {})), list(source[group])
        if ours != theirs:
            extra, missing = sorted(set(ours) - set(theirs)), sorted(set(theirs) - set(ours))
            raise ValueError(f"{path}: the {group} named are not the English file's, in its order: {missing or extra or 'the order differs'}")
        for city, name in names[group].items():
            for key in ("label", "said"):
                if key in name or key == "label":
                    if not (isinstance(name.get(key), str) and name[key].strip()):
                        raise ValueError(f"{path}: {city!r} has no {key}")
    forms = [spanish.get("brief", {}).get("kinds", {}).get("counted")] + [name["counted"] for name in names["calls"].values() if "counted" in name]
    for form in forms:
        if not (isinstance(form, dict) and set(form) == {"one", "many"} and all(isinstance(text, str) and "{count}" in text for text in form.values())):
            raise ValueError(f"{path}: a count of a kind of call needs a form for one and a form for many, each with its count: {form}")
    if "{name}" not in forms[0]["one"] or "{name}" not in forms[0]["many"]:
        raise ValueError(f"{path}: the form every name shares has no place for the name")
    frames = spanish.get("readback", {})
    offense = frames.get("offense")
    if not (isinstance(offense, dict) and set(offense) == {"one", "other"} and all("{The}" in text and "{said}" in text for text in offense.values())) \
            or "{counted}" not in frames.get("call", ""):
        raise ValueError(f"{path}: the sentences a name is read back in are missing")
    if spanish.get("approved"):
        try:
            datetime.date.fromisoformat(spanish.get("approved_on"))
        except (TypeError, ValueError):
            raise ValueError(f"{path}: approved names give the day they were approved, as approved_on") from None
    for group in ("offenses", "calls"):
        for city, name in names[group].items():
            tried = name.get("tried", [])
            if not (isinstance(tried, list) and all(isinstance(text, str) and text.strip() for text in tried)) or name["label"] in tried:
                raise ValueError(f"{path}: what was tried for {city!r} is not a list of other Spanish texts")
    return spanish


def said(name: dict) -> str:
    """A name inside a sentence: its own form for that, or its label with a small first letter."""
    return name.get("said", name["label"][0].lower() + name["label"][1:])


def the(name: dict) -> str:
    """The article an offense's name takes inside a sentence: el, la, los or las."""
    return {(False, False): "el", (True, False): "la", (False, True): "los", (True, True): "las"}[bool(name.get("feminine")), bool(name.get("plural"))]


def counted(spanish: dict, name: dict, count: int) -> str:
    """A count of one kind of call as a sentence says it: "11 llamadas por pelea"."""
    forms = name.get("counted") or spanish["brief"]["kinds"]["counted"]
    return forms["one" if count == 1 else "many"].format(count=count, name=said(name))


def readings_of(spanish: dict, group: str, name: dict) -> list[str]:
    """The Spanish texts one name is read back as: its label, and the name in its place."""
    if group == "offenses":
        sentence = spanish["readback"]["offense"]["other" if name.get("plural") else "one"]
        return [name["label"], sentence.format(The=the(name).capitalize(), said=said(name))]
    return [name["label"], counted(spanish, name, ONE), spanish["readback"]["call"].format(counted=counted(spanish, name, MANY))]


def spanish_texts(spanish: dict) -> list[str]:
    """Every Spanish text the names are read back as, once, in the file's order, with what was tried for a name and dropped."""
    found = [text for group in ("offenses", "calls") for name in spanish["names"][group].values()
             for text in (*readings_of(spanish, group, name), *name.get("tried", []))]
    return list(dict.fromkeys(found))


def readings(path: Path = READINGS) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def back(text: str, read: dict) -> str:
    return f"\"{cell(read[text]['en'])}\"" if text in read else UNREAD


def page(spanish: dict, english: dict, read: dict) -> str:
    texts = spanish_texts(spanish)
    done = [text for text in texts if text in read]
    names = spanish["names"]
    lines = ["# The plain names in Spanish", ""]
    lines += [f"**Approved by the owner, {spanish['approved_on']}.** A new or changed name is his to approve." if spanish.get("approved") else
              "**A draft, not approved.** Every Spanish name here is a proposal, and each is the owner's to approve.", ""]
    lines += [f"{len(names['offenses'])} types of offense and {len(names['calls'])} kinds of call. Each is read back into English by Google's Cloud "
              f"Translation three ways: alone, as a count of one, and inside a sentence. {len(done)} of the {len(texts)} Spanish texts here have been read back."
              if done else
              f"{len(names['offenses'])} types of offense and {len(names['calls'])} kinds of call. **Not read back yet:** none of the {len(texts)} Spanish "
              "texts here has been read back into English.", ""]
    lines += ["\"Read back\" is Google's English for the Spanish, word for word as it gave it. This page is written by `python -m sazips.names` from "
              "`sazips/strings/es.toml`, `sazips/strings/en.toml` and `sazips/strings/readback.json`. To change a name, change the first and run that.", ""]

    waiting = [city for city in names["calls"] if city in UNCONFIRMED]
    if waiting:     # on file, and not on the site: the reading of a short form in each is not confirmed
        lines += [f"**Out of use: {len(waiting)} kinds of call.** The English name of each reads a short form in the city's label that SAPD has not "
                  "confirmed. Since launch the site shows the city's own name for these, in both languages, and the names below stay on file until "
                  "the city answers: " + ", ".join(waiting) + ".", ""]

    lines += ["## Types of offense", "", "| English | Spanish | Read back | In a sentence | Read back |", "| --- | --- | --- | --- | --- |"]
    for city, name in names["offenses"].items():
        label, sentence = readings_of(spanish, "offenses", name)
        lines += [f"| {cell(english['offenses'][city]['label'])} | {cell(label)} | {back(label, read)} | {cell(sentence)} | {back(sentence, read)} |"]

    lines += ["", "## Kinds of call", "", "| English | Spanish | Read back | A count of one | Read back | In a sentence | Read back |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for city, name in names["calls"].items():
        label, one, sentence = readings_of(spanish, "calls", name)
        lines += [f"| {cell(english['calls'][city]['label'])} | {cell(label)} | {back(label, read)} | {cell(one)} | {back(one, read)} | "
                  f"{cell(sentence)} | {back(sentence, read)} |"]
    reworked = [(english[group][city]["label"], text, name["label"]) for group in ("offenses", "calls")
                for city, name in names[group].items() for text in name.get("tried", [])]
    if reworked:
        lines += ["", "## Reworked after reading back", "", "A name that did not come back meaning the same thing was changed. What was tried is kept here, "
                  "with what it read back as.", "", "| English | Tried | Read back | Now |", "| --- | --- | --- | --- |"]
        lines += [f"| {cell(label)} | {cell(text)} | {back(text, read)} | {cell(now)} |" for label, text, now in reworked]
    return "\n".join(lines) + "\n"


def main() -> int:
    sys.stdout.write(page(load(), toml(ENGLISH)["names"], readings()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
