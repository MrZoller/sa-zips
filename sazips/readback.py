"""Reads the Spanish back into English with a second system: Google's Cloud Translation.

    python -m sazips.readback --glossary <glossary.toml> --names <es.toml> --sentences <es.toml> --record <folder> --held <readback.json>
    python -m sazips.readback --glossary <glossary.toml> --names <es.toml> --sentences <es.toml> --record <folder> --held <readback.json> --take
    python -m sazips.readback --check

The Spanish is written by one system and read back by another, so that the owner, who does not read Spanish, can set
the English that comes back beside the English that went in (the spec, "Reading the Spanish back"). This module asks
Google for every Spanish text the record does not hold yet, and then holds the repository's own copy of the readings
to the record: a text with no reading there, or with another reading, fails the run. It words nothing, changes no
Spanish and publishes nothing.

The record is one file, `es-en.json`, kept on the `read-back` branch by the job that runs this: each Spanish text,
the English Google gave for it and the day it was asked. A text the record holds is never sent again, so a run costs
only what is new. `--take` asks Google nothing and needs no key: it copies the record's readings for today's texts
into the repository's copy, which is how a reading reaches a pull request.

The key is one secret of the repository (`ENVIRONMENT`). It goes to Google in a header, never in an address, and it
is never printed: a refusal is reported by its number and Google's own code for it, never by its text. One run sends
at most `BUDGET` characters, so a mistake cannot run up a bill. The standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from . import glossary as glossary_module
from . import names as names_module
from . import spanish as spanish_module

ENVIRONMENT = "GOOGLE_TRANSLATE_KEY"
ENDPOINT = "https://translation.googleapis.com/language/translate/v2"   # Cloud Translation - Basic
RECORD, STATUS = "es-en.json", "status.json"
BY = "Google Cloud Translation, Basic, Spanish to English"
# Google takes at most 128 texts in one request and recommends at most 5,000 characters (its documentation, as read
# on December 4, 2026). Both are kept under.
SEGMENTS, CHARACTERS = 100, 4500
# The most one run may send. Google's first 500,000 characters a month are free. The Spanish site's texts, each
# filled the ways it is read back, are more than this in all: a run sends only what the record does not hold, so a
# part is well under it, and a reading of everything from an empty record would be refused whole.
BUDGET = 100_000


class Refused(Exception):
    """Google did not read the texts back, or the run was not allowed to ask. Its words never hold the key."""


def batches(texts: list[str]) -> list[list[str]]:
    """The texts in the order given, cut into requests Google takes. A text longer than a request's share goes alone."""
    out, batch, size = [], [], 0
    for text in texts:
        if batch and (len(batch) == SEGMENTS or size + len(text) > CHARACTERS):
            out.append(batch)
            batch, size = [], 0
        batch.append(text)
        size += len(text)
    return out + ([batch] if batch else [])


def why(error: urllib.error.HTTPError) -> str:
    """A refusal as its number, Google's code for it and Google's reasons: "403 PERMISSION_DENIED SERVICE_DISABLED".
    Never Google's sentence, which this module has no need to trust with what it was sent."""
    try:
        body = json.loads(error.read().decode("utf-8", "replace")).get("error", {})
    except (ValueError, AttributeError):
        body = {}
    details = body.get("details") if isinstance(body, dict) else None
    reasons = [d["reason"] for d in details or [] if isinstance(d, dict) and isinstance(d.get("reason"), str)]
    status = body.get("status") if isinstance(body, dict) else None
    return " ".join(str(part) for part in [error.code, status if isinstance(status, str) else None, *reasons] if part)


def ask(batch: list[str], key: str, opener=urllib.request.urlopen) -> list[str]:
    """Google's English for each Spanish text of one request, in the order sent."""
    body = json.dumps({"q": batch, "source": "es", "target": "en", "format": "text"}).encode("utf-8")
    request = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Content-Type": "application/json; charset=utf-8", "X-goog-api-key": key})
    try:
        with opener(request, timeout=60) as reply:
            answer = json.loads(reply.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise Refused(f"Google refused: {why(error)}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise Refused("Google could not be reached") from None
    except ValueError:
        raise Refused("Google's answer could not be read") from None
    try:
        read = [item["translatedText"] for item in answer["data"]["translations"]]
    except (KeyError, TypeError):
        raise Refused("Google's answer could not be read") from None
    if len(read) != len(batch) or not all(isinstance(text, str) and text.strip() for text in read):
        raise Refused("Google's answer does not hold one reading for each text")
    return read


def read(texts: list[str], record: dict, key: str | None, today: str, opener=urllib.request.urlopen,
         budget: int = BUDGET, sent: dict | None = None) -> tuple[int, int]:
    """Adds to the record Google's reading of every text it does not hold. Gives how many texts Google read and how
    many characters they were, and keeps the same two counts in `sent` as each request is answered, so that a run
    refused part of the way still says what it used. Nothing is sent when there is no key or the texts are over the
    budget: the run is refused whole."""
    sent = sent if sent is not None else {}
    sent.update(asked=0, characters=0)
    new = [text for text in dict.fromkeys(texts) if text not in record]
    characters = sum(len(text) for text in new)
    if not new:
        return 0, 0
    if not key:
        raise Refused(f"no key: the repository has no secret named {ENVIRONMENT}")
    if characters > budget:
        raise Refused(f"over the budget: {characters:,} characters to send, and one run may send {budget:,}")
    for batch in batches(new):
        for text, english in zip(batch, ask(batch, key, opener)):
            record[text] = {"en": english, "read": today}
        sent["asked"] += len(batch)
        sent["characters"] += sum(len(text) for text in batch)
    return sent["asked"], sent["characters"]


def compare(texts: list[str], record: dict, held: dict) -> tuple[list[str], list[str]]:
    """The texts the repository's copy has no reading for, and the ones it reads another way than the record."""
    missing = [text for text in dict.fromkeys(texts) if text not in held]
    differ = [text for text in dict.fromkeys(texts) if text in held and held[text] != record.get(text)]
    return missing, differ


def load(path: Path) -> dict:
    """A file of readings: each Spanish text, with Google's English and the day it was asked. No file is no readings."""
    if not path.exists():
        return {}
    found = json.loads(path.read_text(encoding="utf-8"))
    for text, reading in found.items():
        if not (isinstance(reading, dict) and set(reading) == {"en", "read"}
                and all(isinstance(value, str) and value for value in reading.values())):
            raise ValueError(f"{path}: the reading of {text!r} is not an English text and a day")
    return found


def save(path: Path, readings: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(sorted(readings.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main(argv=None, opener=urllib.request.urlopen, today: str | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sazips.readback", description=__doc__.split("\n\n")[0])
    parser.add_argument("--glossary", type=Path, action="append", default=[], help="a glossary whose Spanish is read back")
    parser.add_argument("--names", type=Path, action="append", default=[], help="a Spanish strings file whose plain names are read back")
    parser.add_argument("--sentences", type=Path, action="append", default=[],
                        help="a Spanish strings file whose sentences are read back, each filled as a reader meets it")
    parser.add_argument("--record", type=Path, help="the folder that holds the record, es-en.json")
    parser.add_argument("--held", type=Path, help="the repository's own copy of the readings")
    parser.add_argument("--take", action="store_true", help="copy the record's readings into the repository's copy, and ask Google nothing")
    parser.add_argument("--check", action="store_true", help="only ask whether Google accepts the key")
    args = parser.parse_args(argv)
    today = today or datetime.date.today().isoformat()
    key = os.environ.get(ENVIRONMENT, "").strip() or None

    if args.check:
        try:
            if not key:
                raise Refused(f"no key: the repository has no secret named {ENVIRONMENT}")
            ask(["hola"], key, opener)
        except Refused as refused:
            print(refused, file=sys.stderr)
            return 1
        print("Google accepts the key.")
        return 0

    if not ((args.glossary or args.names or args.sentences) and args.record and args.held):
        parser.error("name a glossary, a file of names or a file of sentences, the record's folder and the repository's copy")
    texts = [text for path in args.glossary for text in glossary_module.spanish(glossary_module.load(path))]
    texts += [text for path in args.names for text in names_module.spanish_texts(names_module.load(path))]
    texts += [text for path in args.sentences for text in spanish_module.spanish_texts(spanish_module.load(path))]
    record, held = load(args.record / RECORD), load(args.held)

    if args.take:
        absent = [text for text in dict.fromkeys(texts) if text not in record]
        save(args.held, {text: record[text] for text in dict.fromkeys(texts) if text in record})
        print(f"{len(dict.fromkeys(texts)) - len(absent)} of {len(dict.fromkeys(texts))} texts have a reading in the record.")
        for text in absent:
            print(f"  not read yet: {text}")
        return 1 if absent else 0

    status = {"day": today, "by": BY, "texts": len(dict.fromkeys(texts)), "asked": 0, "characters": 0}
    try:
        read(texts, record, key, today, opener, sent=status)
    except Refused as refused:
        status.update(ok=False, why=str(refused))
        save(args.record / RECORD, record)          # what was read before the refusal is kept
        (args.record / STATUS).write_text(json.dumps(status, indent=1) + "\n", encoding="utf-8")
        print(refused, file=sys.stderr)
        return 1
    save(args.record / RECORD, record)
    missing, differ = compare(texts, record, held)
    status.update(ok=not (missing or differ), missing=len(missing), differ=len(differ),
                  why=None if not (missing or differ) else "the pull request's copy of the readings is not the record's")
    (args.record / STATUS).write_text(json.dumps(status, indent=1) + "\n", encoding="utf-8")
    print(f"{status['asked']} texts sent to Google, {status['characters']:,} characters. The record holds {len(record)}.")
    for label, found in (("no reading in the pull request's copy", missing), ("another reading in the pull request's copy", differ)):
        for text in found:
            print(f"  {label}: {text}")
    return 0 if status["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
