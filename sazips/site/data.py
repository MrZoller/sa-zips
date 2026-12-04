"""The data file beside a brief: the brief's figures as numbers under fixed names, for a program to read.

A brief has two copies beside it. The copy as text is for reading. This one is for code: a count is a number, a wait
is in seconds, a share is the two counts it is taken from, and every list is whole. It holds what the brief shows and
no more, and it gives a change as the two counts, never as a percent: the site says a percent only from 30
(sazips/brief.py), and a program that wants one can see what it would be taken from.

The names in it are the file's own and are the same in every language. Its words are the page's: the opening
sentences, what to keep in mind, the rule, the dates line, and the site's and the city's name for each type of offense
and kind of call. Its one line of its own says how to cite the page (`brief.data.cite` in the strings file). A reading
is one of the rule's six, as a short code, and `readings` gives the site's words for each.

`None` means the brief has nothing to give: no record that far back, no receipt because the reading is not a flag, or
too few timed calls for a wait, in which case `needed` says how many it takes.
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
    last = v.last
    return {**measured(v),
            "last_month": {"month": last.month, "count": last.count, "usual_low": last.usual_low, "usual_high": last.usual_high, "side": last.side},
            "same_month_last_year": v.year_ago,
            "by_month": [{"month": month, "count": series.get(month, 0)} for month in months.span(first, v.this.month)],
            "receipt": receipt, "records_at_the_city": records}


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
    status = words.raw("ui.brief.status")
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
        "file": "brief", "version": VERSION, "language": language, "zip": zip_code, "month": month,
        "page": at["page"], "as_text": at["text"],
        "summary": [line.text for line in said["lead"]],
        "cite": words.raw("brief.data.cite").format(zip=zip_code, month=words.month_year(month), address=at["page"]),
        "source": {
            "said": words.raw("brief.text.source").format(records=" ".join(line.text for line in sentences.dates(words, last_day, pulled))),
            "records_through": last_day, "pulled": pulled, "license": at["license"],
            "offenses_file": at["offenses_file"], "calls_file": at["calls_file"], "corrections": at["corrections"],
        },
        # What a call is and what an offense report is go with the figures wherever they are taken, then the page's
        # "How to read this", then the line every copy ends on.
        "keep_in_mind": [*sentences.keep_in_mind(words, said), words.raw("ui.brief.crime.caveat"), words.raw("receipt.text.ranking")],
        "rule": words.raw("receipt.text.rule"),
        "readings": {code: status[code] for code in READINGS},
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
