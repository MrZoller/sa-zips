"""Add the dates line to the mockups and retire the word "provisional".

Run once against a folder of .dc.html boards. Every replacement must match
exactly once, so a second run fails loudly instead of doubling anything.
"""
import pathlib, sys

root = pathlib.Path(sys.argv[1])

LABEL = ("font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; "
         "letter-spacing: 0.14em; text-transform: uppercase; color: #15130F")

def dates(through):
    return (
        f'<div style="margin-top: 6px; {LABEL}">How current this is</div>\n'
        f'<div>Records through {through}, as pulled from the city\'s files on November 24, 2026.</div>\n'
        '<div>If the city later changes a number shown here, the corrections log says so.</div>\n'
    )

FRONT_SOURCE = "<div>This is not a ranking. Source: SAPD Offenses, Open Data SA, CC BY."
BRIEF_SOURCE = "<div>Sources: SAPD Calls for Service and SAPD Offenses, Open Data SA, CC BY. Independent"
STILL = "<div>Counts are offenses reported to San Antonio police. Months are compared per day, and recent months can still change.</div>"
STILL_NEW = "<div>Counts are offenses reported to San Antonio police. Months are compared per day.</div>"

EDITS = {
    "AlmanacFront.dc.html": [
        (STILL, STILL_NEW),
        (FRONT_SOURCE, dates("October 31, 2026") + FRONT_SOURCE),
    ],
    "AlmanacFrontQuiet.dc.html": [
        (STILL, STILL_NEW),
        (FRONT_SOURCE, dates("July 31, 2026") + FRONT_SOURCE),
    ],
    "AlmanacBrief.dc.html": [
        (" Counts for recent months can still change as reports are filed and revised.", ""),
        (BRIEF_SOURCE, dates("October 31, 2026") + BRIEF_SOURCE),
    ],
    "AlmanacBriefSmall.dc.html": [
        (BRIEF_SOURCE, dates("October 31, 2026") + BRIEF_SOURCE),
    ],
    "AlmanacReceipt.dc.html": [
        ("License CC BY. City file updated November 24, 2026.",
         "License CC BY. Records through October 31, 2026, as pulled from the city's files on November 24, 2026."),
        ("October is provisional. The city's next refresh can still change it.",
         "If the city later changes these records, this receipt changes with them, and the corrections log says so."),
    ],
    "AlmanacMethods.dc.html": [
        ("The city refreshes both files early each month. SA Zips pulls them then and keeps a dated copy of every pull, so any past figure can be rebuilt.",
         "The city adds each month after it ends. SA Zips pulls both files then and keeps a dated copy of every pull, so any past figure can be rebuilt."),
        (">First and latest months</span>", ">Dates and the first month</span>"),
        ("The latest month is marked provisional until the city's next refresh confirms it. The city's files start in January 2023, so February 2024 is the first month that can be judged.",
         "Every page gives the last day its records cover and the day they were pulled. The city's files start in January 2023, so February 2024 is the first month that can be judged."),
        ("The city keeps revising its files. When a figure already published here changes, the change goes in the corrections log.",
         "The city can change any month at any time. When a figure already published here changes, the change goes in the corrections log."),
    ],
    "AlmanacFaq.dc.html": [
        ("Once a month, after the city refreshes its files early in the month. The latest month is marked provisional, because the city keeps revising its files. When a figure the site has published changes, the corrections log records it.",
         "Once a month, after the city adds the month that just ended. Every page gives the day its records were pulled. The city can change any month at any time, and when a figure the site has published changes, the corrections log records it."),
    ],
    "AlmanacCorrections.dc.html": [
        (">Still provisional<", ">Every month is rechecked<"),
        ("October 2026 is the latest month. The city's next refresh will confirm it, and any change will be listed here.",
         "Each monthly pull is compared with every figure published here, for old months as well as new. Whatever changed is listed."),
        (">September is confirmed<", ">38 published figures changed<"),
        ("The city's November refresh changed 38 of the 132 September figures published here. Most moved by one or two.",
         "The November pull differs from 38 figures published here, for August and September. Most moved by one or two."),
        (">After each refresh<", ">After each monthly pull<"),
        ("SA Zips compares the city's new files with its last dated copy. Each month gets one entry that counts the published figures that moved, with the full list in a data file.",
         "SA Zips compares the city's files with its last dated copy, for every month it has published. Each pull gets one entry that counts the figures that moved, with the full list in a data file."),
    ],
}

for name, edits in EDITS.items():
    path = root / name
    text = path.read_text(encoding="utf-8")
    for old, new in edits:
        if text.count(old) != 1:
            sys.exit(f"{name}: expected one match, found {text.count(old)}: {old[:70]!r}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print("edited", name, len(edits))
