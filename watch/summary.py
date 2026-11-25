#!/usr/bin/env python3
"""Weekly summary of what the daily watch recorded.

The daily watch opens an issue when a new month appears or when it fails. It
says nothing when the city changes a month it already posted: it only writes
that down. This reads the record and says, once a week, what moved.

    python watch/summary.py <record folder> [--until YYYY-MM-DD] [--days 7] [--out FILE]

The week ends on --until, which defaults to yesterday (UTC). Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from watch import FILES, MONTH


def load(path: Path) -> list:
    if not path.exists():
        return []
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def week(until: date, days: int) -> list:
    return [(until - timedelta(days=n)).isoformat() for n in range(days - 1, -1, -1)]


def number(text) -> int:
    return int(text) if text not in ("", None) else 0


def summarize(checks: list, changes: list, days: list) -> dict:
    """Everything the summary says, worked out from the record's two logs."""
    out = {"days": days, "files": {}, "arrivals": [], "posted": [], "missed": []}
    for name in FILES:
        mine = sorted((c for c in checks if c["file"] == name), key=lambda c: c["checked_at"])
        good = [c for c in mine if c["result"] in ("ok", "first")]
        began = mine[0]["checked_at"][:10] if mine else None
        due = [d for d in days if began and d >= began]
        done = {c["checked_at"][:10] for c in good}
        for day in due:
            if day not in done:
                notes = [c["note"] for c in mine if c["checked_at"][:10] == day and c["result"] == "failed"]
                out["missed"].append((day, name, notes[-1] if notes else "no check ran"))

        stamp_days, previous = set(), None
        for check in good:
            day = check["checked_at"][:10]
            if previous is not None and check["city_last_modified"] != previous and day in days:
                stamp_days.add(day)
            previous = check["city_last_modified"]

        arrived = set()
        for check in good:
            day = check["checked_at"][:10]
            if day in days:
                for month in check["months_new"].split():
                    arrived.add((check["checked_at"], month))
                    out["arrivals"].append((day, name, month))

        latest = [c for c in good if c["checked_at"][:10] <= days[-1]]
        out["files"][name] = {
            "checks_due": len(due),
            "checks_done": len([d for d in due if d in done]),
            "rows": number(latest[-1]["rows"]) if latest else None,
            "last_record": latest[-1]["last_record"] if latest else None,
            "stamp_days": len(stamp_days),
        }

        for change in changes:
            if change["file"] != name or change["seen_at"][:10] not in days:
                continue
            if change["before"] == "" and (change["seen_at"], change["month"]) in arrived:
                continue  # part of a month arriving, not a change to a posted month
            out["posted"].append({
                "file": name, "zip": change["zip"], "month": change["month"],
                "before": number(change["before"]), "after": number(change["after"]),
            })
    out["missed"].sort()
    out["arrivals"].sort()
    return out


# --- Saying it in plain words ----------------------------------------------


def day_name(text: str, year: bool = False) -> str:
    d = datetime.strptime(text, "%Y-%m-%d")
    return f"{d:%B} {d.day}, {d.year}" if year else f"{d:%B} {d.day}"


def month_name(text: str) -> str:
    return datetime.strptime(text, "%Y-%m").strftime("%B %Y") if MONTH.match(text) else (text or "no month")


def plural(n: int, word: str) -> str:
    return f"{n:,} {word}" if n == 1 else f"{n:,} {word}s"


def headline(summary: dict) -> str:
    days = summary["days"]
    span = f"Week of {day_name(days[0])} to {day_name(days[-1], year=True)}"
    parts = []
    months = sorted({month for _, _, month in summary["arrivals"]})
    if months:
        parts.append(", ".join(month_name(m) for m in months) + " arrived")
    if summary["posted"]:
        parts.append(f"{plural(len(summary['posted']), 'count')} changed in months already posted")
    missed = sorted({day for day, _, _ in summary["missed"]})
    if missed:
        parts.append(f"the check missed {plural(len(missed), 'day')}")
    return f"{span}: {'; '.join(parts) if parts else 'nothing changed'}."


def render(summary: dict) -> str:
    lines = [f"**{headline(summary)}**", ""]

    due = max((f["checks_due"] for f in summary["files"].values()), default=0)
    missed = sorted({day for day, _, _ in summary["missed"]})
    lines.append(f"- **Checks:** ran on {due - len(missed)} of {plural(due, 'day')}.")
    for day, name, note in summary["missed"]:
        lines.append(f"  - {day_name(day)}, {FILES[name]['title']}: {note}")

    if summary["arrivals"]:
        lines.append("- **New months:**")
        for day, name, month in summary["arrivals"]:
            lines.append(f"  - {month_name(month)} first appeared in {FILES[name]['title']} on {day_name(day)}.")
    else:
        lines.append("- **New months:** none.")

    posted = summary["posted"]
    if posted:
        lines.append(f"- **Months already posted:** {plural(len(posted), 'count')} changed.")
        groups = {}
        for change in posted:
            groups.setdefault((change["file"], change["month"]), []).append(change)
        for (name, month), group in sorted(groups.items(), key=lambda g: (g[0][0], g[0][1]), reverse=True)[:8]:
            net = sum(c["after"] - c["before"] for c in group)
            moved = ("no change in the total" if net == 0 else
                     f"{abs(net):,} {'more' if net > 0 else 'fewer'} {'record' if abs(net) == 1 else 'records'} in all")
            lines.append(f"  - {FILES[name]['title']}, {month_name(month)}: {plural(len(group), 'count')}, {moved}.")
        if len(groups) > 8:
            lines.append(f"  - And {len(groups) - 8} more months. The full list is in `changes.csv`.")
        biggest = max(posted, key=lambda c: abs(c["after"] - c["before"]))
        lines.append(f"  - Largest single change: {biggest['zip'] or 'no zip'} in {month_name(biggest['month'])} "
                     f"went from {biggest['before']:,} to {biggest['after']:,} ({FILES[biggest['file']]['title']}).")
    else:
        lines.append("- **Months already posted:** no count changed.")

    for name, facts in summary["files"].items():
        if facts["rows"] is None:
            lines.append(f"- **{FILES[name]['title']}:** not checked yet.")
            continue
        stamp = (f"The city's last-modified stamp moved on {plural(facts['stamp_days'], 'day')}."
                 if facts["stamp_days"] else "The city's last-modified stamp did not move.")
        lines.append(f"- **{FILES[name]['title']}:** {facts['rows']:,} rows, newest record {day_name(facts['last_record'], year=True)}. {stamp}")

    lines += ["", "From the record on the `watch-data` branch. Counts are by zip and month. "
              "A change inside a zip's month that leaves its total the same is not seen."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("record", type=Path, help="folder holding the record")
    parser.add_argument("--until", help="last day of the week, YYYY-MM-DD (default: yesterday, UTC)")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--out", type=Path, help="write the summary here as well as printing it")
    args = parser.parse_args(argv)

    until = date.fromisoformat(args.until) if args.until else datetime.now(timezone.utc).date() - timedelta(days=1)
    summary = summarize(load(args.record / "checks.csv"), load(args.record / "changes.csv"), week(until, args.days))
    text = render(summary)
    print(text, end="")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    step = os.environ.get("GITHUB_STEP_SUMMARY")
    if step:
        with open(step, "a") as handle:
            handle.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
