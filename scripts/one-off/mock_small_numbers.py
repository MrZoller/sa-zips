"""One-off, November 26, 2026: say the new rule for small numbers wherever a mockup stated the old one.

Until that day a measure under 30 a month was "too few to judge" whatever it did. Now it is called out when its
change is more than luck could explain (docs/small-numbers-test.md). This rewrites the sentences that said otherwise,
and three lines on the methods page that earlier decisions had left behind.

Run from the repository root:  python scripts/one-off/mock_small_numbers.py
"""
import re
from pathlib import Path

MOCKS = Path("design/mockups")
CHANGES = {
    "AlmanacReceipt.dc.html": [
        ("Only types that average 30 or more a month here are listed.",
         "Types that average 30 or more a month here are listed. A smaller type is listed only when its change is more than luck could explain."),
    ],
    "AlmanacFaq.dc.html": [
        ("Where a zip averages fewer than 30 offenses a month, its crime figures are marked too few to judge and are never flagged, because small counts swing too much.",
         "Where a zip averages fewer than 30 offenses a month, its crime figures are marked too few to judge, because luck alone swings a small count a long way. "
         "Such a zip is called out only when a change is more than luck could explain."),
    ],
    "AlmanacBriefSmall.dc.html": [
        ('"Too few to judge" means the zip averages fewer than 30 a month of that measure, so its counts swing too much to call any month unusual.',
         '"Too few to judge" means the zip averages fewer than 30 a month of that measure, so luck alone swings its counts a long way. '
         "It is called out only when a change is more than luck could explain."),
    ],
    "AlmanacBrief.dc.html": [
        ("These average fewer than 30 calls a month here, so one or two calls can swing them.",
         "These average fewer than 30 calls a month here. A kind that small is called out only when its change is more than luck could explain."),
    ],
    "AlmanacMethods.dc.html": [
        ("The zip averages fewer than 30 a month of that measure, so one or two records can swing it. The brief shows the total and the usual range, with no flag and no breakdown by type.",
         "The zip averages fewer than 30 a month of that measure, and luck alone swings a count that small. It is called out only when luck would put the month "
         "that far out less than 1 time in 1,000. Otherwise the brief shows the total and the usual range, with no label."),
        # Left behind by the decisions of November 26 on waits by hour and on the list of kinds of call.
        ("Waits appear once a zip has 100 timed calls in the last 12 months.",
         "Waits appear once a zip has 100 timed calls in the last 12 months, and for an hour of the day once it has 50."),
        ("Shares are shown only for kinds of call with at least 50 calls.",
         "Each kind with at least 50 calls has its own row, and the smaller kinds are added together. Kinds that officers mostly start themselves, such as traffic stops, are listed apart."),
        (">Gunfire<", ">Shots fired or heard<"),
    ],
}


# The canvas shows at most 8,000 pixels of a screen, and the new sentences took the methods page past it. These three
# sample rows of plain names came out to make room. The page itself lists every name; the mockup says these are the first rows.
ROWS_OUT = ("Vandalism", "Drugs", "Stolen vehicle")
ROW = re.compile(r'<div style="display: grid; grid-template-columns: minmax\(0, 0\.8fr\) minmax\(0, 1\.4fr\);[^>]*>.*?</div>\n?', re.S)


def main():
    methods = MOCKS / "AlmanacMethods.dc.html"
    text = methods.read_text()
    for name in ROWS_OUT:
        rows = [found for found in ROW.finditer(text) if f">{name}<" in found.group(0)]
        assert len(rows) == 1, name
        text = text[:rows[0].start()] + text[rows[0].end():]
    methods.write_text(text)
    for name, pairs in CHANGES.items():
        path = MOCKS / name
        text = path.read_text()
        for old, new in pairs:
            assert text.count(old) == 1, (name, text.count(old), old[:60])
            text = text.replace(old, new)
        path.write_text(text)


if __name__ == "__main__":
    main()
