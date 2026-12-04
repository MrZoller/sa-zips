"""The data file beside a page: the page's figures as numbers under fixed names, for a program to read.

A brief, a receipt, a month's front page and its list of every zip each have two copies beside them. The copy as text
is for reading. This one is for code: a count is a number, a wait is in seconds, a share is the two counts it is taken
from, and every list is whole. It holds what the page shows and no more, and it gives a change as the two counts,
never as a percent: the site says a percent only from 30 (sazips/brief.py), and a program that wants one can see what
it would be taken from.

The names in a file are the file's own and are the same in every language. Its words are the page's: the sentences
the page opens with, what to keep in mind, the rule, the line that dates the records, and the site's and the city's
name for each type of offense and kind of call. Its one line of its own says how to cite the page (`data.cite` in the
strings file). A reading is one of the rule's six, as a short code, and `readings` gives the site's words for each.

`None` means the page has nothing to give: no record that far back, no receipt because the reading is not a flag, no
brief because the zip has none, or too few timed calls for a wait, in which case `needed` says how many it takes.
"""

from __future__ import annotations

import json

from .. import months, rules, sentences

VERSION = 1
READINGS = (rules.HIGH, rules.LOW, rules.ABOVE, rules.BELOW, rules.INSIDE, rules.FEW)


def dumps(data: dict) -> str:
    """The file as it is written: one line, in UTF-8, with every name in the order the brief gives things."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def measured(v: rules.Verdict) -> dict:
    """One count against its own usual range, stated for a month of this length, and what the rule makes of it."""
    return {"count": v.this.count, "usual_low": v.this.usual_low, "usual_high": v.this.usual_high, "reading": v.status}


def over_months(v: rules.Verdict, series: dict, first: str, receipt, records) -> dict:
    """A zip's count for the month, last month's against its own range, the same month a year back, and the months
    its chart draws, from `first`."""
    return {**measured(v), "last_month": last_month(v), "same_month_last_year": v.year_ago,
            "by_month": [{"month": month, "count": series.get(month, 0)} for month in months.span(first, v.this.month)],
            "receipt": receipt, "records_at_the_city": records}


def last_month(v: rules.Verdict) -> dict:
    """Last month's count against its own usual range. It has a side and no reading: the rule makes a reading of two months."""
    last = v.last
    return {"month": last.month, "count": last.count, "usual_low": last.usual_low, "usual_high": last.usual_high, "side": last.side}


def head(file: str, at: dict, language: str, **named) -> dict:
    """What every data file opens with: what it is, what it is of, and where its page and its copy as text are."""
    return {"file": file, "version": VERSION, "language": language, **named, "page": at["page"], "as_text": at["text"]}


def source(said: str, last_day: str, pulled: str, at: dict) -> dict:
    """Where the figures come from: the page's own line, then the same as values. A file read from one of the city's
    two files gives nothing for the other."""
    return {"said": said, "records_through": last_day, "pulled": pulled, "license": at["license"],
            "offenses_file": at.get("offenses_file"), "calls_file": at.get("calls_file"), "corrections": at["corrections"]}


def readings(words: sentences.Words) -> dict:
    status = words.raw("ui.brief.status")
    return {code: status[code] for code in READINGS}


def wait(reading, fine: bool = True) -> dict:
    """A wait read from timed calls. With too few of them the waits are None, and `needed` says how many it takes."""
    found = {"calls": reading.calls, "timed": reading.timed, "needed": reading.needed, "typical_seconds": reading.median}
    if fine:
        found.update(three_in_four_seconds=reading.three_in_four, nine_in_ten_seconds=reading.nine_in_ten, over_an_hour=reading.over_an_hour)
    return found


def ended(ending) -> dict:
    return {"calls": ending.calls, "report_written": ending.report, "no_report": ending.no_report, "cancelled": ending.cancelled, "other": ending.other}


def brief(words: sentences.Words, b, tables, said: dict, at: dict, last_day: str, pulled: str, area: str | None,
          crime_from: str, calls_from: str, language: str = "en") -> dict:
    """What a brief's data file holds. `b` is the brief (sazips/brief.py), `said` its page's sentences, and `at` every
    address the file gives, each in full: the page, its copy as text, the two files at the city, the corrections log,
    the receipts by measure and by kind, and the month's records at the city by measure. `area` is where the zip
    sits, in the site's words. `crime_from` and `calls_from` are the first months the page's two charts draw."""
    zip_code, month = b.zip_code, b.month

    def kind(listed) -> dict:
        return {"kind": words.call(listed.name)["label"], "city_name": listed.name, **measured(listed.verdict),
                "receipt": at["receipts"]["kinds"].get(listed.name)}

    def offense(row) -> dict:
        return {"type": words.offense(row.name)["label"], "city_name": row.name, "class": tables.groups[row.name].lower(),
                "count": row.now, "year_before": row.before}

    def how_ended(row) -> dict:
        return {"kind": words.call(row.name)["label"], "city_name": row.name, **ended(row.ending)}

    by_class = lambda split: {name.lower(): count for name, count in split.items()}
    by_year = lambda years: [{"year": int(year), "count": count} for year, count in years]
    covered, listing, waited = b.coverage, b.listing, b.waited
    return {
        **head("brief", at, language, zip=zip_code, month=month),
        "summary": [line.text for line in said["lead"]],
        "cite": words.raw("data.cite.brief").format(zip=zip_code, month=words.month_year(month), address=at["page"]),
        "source": source(words.raw("brief.text.source").format(records=" ".join(line.text for line in sentences.dates(words, last_day, pulled))),
                         last_day, pulled, at),
        # What a call is and what an offense report is go with the figures wherever they are taken, then the page's
        # "How to read this", then the line every copy ends on.
        "keep_in_mind": [*sentences.keep_in_mind(words, said), words.raw("ui.brief.crime.caveat"), words.raw("receipt.text.ranking")],
        "rule": words.raw("receipt.text.rule"),
        "readings": readings(words),
        "where": {
            "patrol_area": area,
            "inside_san_antonio_percent": round(covered.inside, 1),
            "other_cities": [{"name": name, "percent": round(share, 1)} for name, share in covered.cities],
            "outside_any_city_percent": round(covered.outside, 1),
            "said": said["inside"].text,
        },
        "reported_crime": {
            **over_months(b.crime, tables.offenses.by_zip.get(zip_code, {}), crime_from, at["receipts"].get("crime"), at["records"]["crime"]),
            "types_over_12_months": [offense(row) for row in b.types],
            "by_class_over_12_months": by_class(b.split),
            "by_year_january_through_this_month": by_year(b.by_year),
            # The city is set beside a zip only by how much each changed: these are the counts those changes are taken from.
            "city": {"count": b.city_crime.this.count, "same_month_last_year": b.city_crime.year_ago,
                     "by_class_over_12_months": by_class(b.city_split), "by_year_january_through_this_month": by_year(b.city_by_year)},
        },
        "police_calls": {
            **over_months(b.calls, tables.calls.by_zip.get(zip_code, {}), calls_from, at["receipts"].get("calls"), at["records"]["calls"]),
            "over_12_months": {"count": b.calls_year[0], "year_before": b.calls_year[1]},
            # The four parts of the page's list, in the page's order within each.
            "kinds": {"outside_usual_range": [kind(listed) for listed in b.kinds.outside],
                      "inside_usual_range": [kind(listed) for listed in b.kinds.inside],
                      "started_by_officers": [kind(listed) for listed in b.kinds.officers],
                      "too_few_to_judge": [kind(listed) for listed in b.kinds.few]},
            "waits_over_12_months": {
                "non_emergency": wait(waited.non_emergency),
                "emergency": wait(waited.emergency, fine=False),
                "by_hour": [{"hour": hour, **{key: value for key, value in wait(waited.by_hour[hour], fine=False).items() if key != "calls"}}
                            for hour in sorted(waited.by_hour)],
            },
            "how_calls_ended_over_12_months": {
                "all": ended(listing.everything),
                "kinds": [how_ended(row) for row in listing.people],
                "started_by_officers": [how_ended(row) for row in listing.officers],
                "smaller_kinds_together": {"kinds": listing.smaller_kinds, **ended(listing.smaller)},
            },
            "city": {"count": b.city_calls.this.count, "same_month_last_year": b.city_calls.year_ago,
                     "over_12_months": {"count": b.city_calls_year[0], "year_before": b.city_calls_year[1]},
                     "non_emergency_typical_seconds": b.city_wait.median},
        },
    }


def receipt(words: sentences.Words, zip_code: str | None, v: rules.Verdict, said: dict, at: dict, pulled: str, of: str,
            kind: str | None = None, by_officers: bool = False, reports: int | None = None, language: str = "en") -> dict:
    """What a receipt's data file holds, for a zip's reported crime, its calls or one kind of call in it, or for the
    whole city's reported crime, which has no zip. `v` is the flagged verdict, `said` the receipt's sentences, and
    `of` what was counted: "reported_crime", "police_calls" or "kind_of_call". `kind` is the city's name for the one
    kind, `by_officers` whether police mostly start it, and `reports` the police reports a zip's offenses came from."""
    t = sentences.receipt_words(words, zip_code, of != "reported_crime", words.call(kind)["label"] if kind else None)
    month, counted = v.this.month, [(m, n) for m, n in v.baseline] + [(v.last.month, v.last.count), (v.this.month, v.this.count)]
    per_day = lambda value: round(float(value), 3)
    row = lambda named, name, verdict: {named: (words.call if named == "kind" else words.offense)(name)["label"], "city_name": name, **measured(verdict)}

    drove = None
    if "drove" in said:         # a kind of call has no parts to list
        lines = ([said["outside"].text] if said.get("outside") else []) + [line.text for line in said["drove"]]
        drove = ({"said": lines, "types": [row("type", name, verdict) for name, verdict in said["judged"]]} if of == "reported_crime" else
                 {"said": lines, "kinds": [row("kind", name, verdict) for name, verdict in said["judged"]],
                  "started_by_officers": [row("kind", name, verdict) for name, verdict in said["judged_officers"]]})
    place = "city" if zip_code is None else "kind" if kind else "calls" if of == "police_calls" else "zip"
    return {
        **head("receipt", at, language, zip=zip_code, month=month, of=of,
               kind_of_call={"kind": words.call(kind)["label"], "city_name": kind, "started_by_officers": by_officers} if kind else None),
        "summary": [line.text for line in (said["headline"], said["last"], said["why"], said["extreme"], said.get("began"), said["small"]) if line],
        "cite": words.raw(f"data.cite.receipt.{place}").format(zip=zip_code, month=words.month_year(month), address=at["page"],
                                                               kind=words.call(kind)["label"] if kind else None),
        "source": source(said["source"].text, f"{month}-{months.days_in(month):02d}", pulled, at),
        "what_was_counted": [line.text for line in said["counted"]],
        "keep_in_mind": [*[line.text for line in said["mind"]], t["ranking"]],
        "rule": t["rule"],
        "readings": readings(words),
        **measured(v), "last_month": last_month(v),
        # The 14 months the receipt draws: the 12 of the usual range, last month and this one. The rule compares
        # months per day, so each has its days.
        "by_month": [{"month": m, "count": n, "days": months.days_in(m)} for m, n in counted],
        "per_day": {"usual_low": per_day(v.low_per_day), "usual_high": per_day(v.high_per_day), "average": per_day(v.average_per_day)},
        "what_drove_it": drove,
        "police_reports": reports,
        "records_at_the_city": at["records"],
    }


def zip_row(zip_code: str, v: rules.Verdict, area: str | None, brief: str | None, receipt: str | None, **more) -> dict:
    """One zip of a front page or of the list of every zip: where it is, its count against its own usual range, last
    month's, and where its brief and its receipt are."""
    return {"zip": zip_code, "patrol_area": area, **measured(v), "last_month": last_month(v), **more, "brief": brief, "receipt": receipt}


def front(words: sentences.Words, ed, said: dict, rows: dict, at: dict, last_day: str, pulled: str, featured: str | None,
          language: str = "en") -> dict:
    """What a month's front page's data file holds. `ed` is the edition (sazips/edition.py), `said` the page's
    sentences, and `rows` the zips the page lists, by the page's four groups, each a row made by `zip_row`. `featured`
    is the flagged zip the page's box leads into, in a month with one."""
    page, month = words.raw("ui.front"), ed.month
    return {
        **head("front_page", at, language, month=month),
        "summary": [line.text for line in (said["headline"], said["city"], said["with_city"], said["rest"]) if line],
        "cite": words.raw("data.cite.front").format(month=words.month_year(month), address=at["page"]),
        "source": source(" ".join([words.raw("ui.zips.source"), *[line.text for line in sentences.dates(words, last_day, pulled)]]), last_day, pulled, at),
        "keep_in_mind": [page["map_caption"], *page["read_lines"]],
        "readings": readings(words),
        "methods": at["methods"],
        # What the page counts: the zips judged on reported crime, those it flags, and those outside their range that it does not.
        "zips_judged": len(ed.judged), "zips_flagged": len(ed.flagged), "zips_outside_not_flagged": len(ed.outside),
        # The city's own reading, which this page says once. Its receipt is there in a month when the rule flags it.
        "city": {**measured(ed.city), "same_month_last_year": ed.city.year_ago, "receipt": at["city_receipt"]},
        "featured": {"zip": featured, "said": said["teaser"][featured].text, "receipt": at["featured_receipt"]} if featured else None,
        "zips": rows,
        # The line the page sets over a group, by the group it is over: it speaks of "these", so it stays with them.
        "notes": {"outside_usual_range": said["outside_note"].text} if said["outside_note"] else {},
        "every_zip": at["every_zip"],
    }


def every_zip(words: sentences.Words, said: dict, rows: dict, notes: dict, at: dict, month: str, last_day: str, pulled: str,
              language: str = "en") -> dict:
    """What the data file of a month's list of every zip holds: each zip with an offense on file, under its reading,
    as the page lists them. `rows` is those zips by the page's five groups, and `notes` the line the page sets over
    a group, by the group it is over. A group with no zip in it keeps no line: the page does not draw that group."""
    page = words.raw("ui.front")
    return {
        **head("every_zip", at, language, month=month),
        "summary": [said["headline"].text, page["box_all_text"].format(month=words.month(month))],
        "cite": words.raw("data.cite.zips").format(month=words.month_year(month), address=at["page"]),
        "source": source(" ".join([words.raw("ui.zips.source"), *[line.text for line in sentences.dates(words, last_day, pulled)]]), last_day, pulled, at),
        "keep_in_mind": list(page["read_lines"]),
        "readings": readings(words),
        "methods": at["methods"],
        "zips": rows,
        "notes": {name: note for name, note in notes.items() if rows[name]},
    }
