"""Replace the mockups' note that "NOR" is an assumption with what it means.

    python scripts/one-off/nor_definition.py <mockups dir>

NOR is the city's label for No Official Report: the officer wrote no report
and closed the call with a short code. Sources are in docs/spec.md.
Every replacement must match exactly once.
"""
import sys
from pathlib import Path

root = Path(sys.argv[1])
BRIEF = ('"No report" is the file\'s NOR outcome. That reading is an assumption to confirm with the city.',
         '"No report" is the city\'s NOR outcome: no official report was written for the call.')
EDITS = {
    "AlmanacBrief.dc.html": [BRIEF],
    "AlmanacBriefSmall.dc.html": [BRIEF],
    "AlmanacMethods.dc.html": [
        (">An assumption<", ">What NOR means<"),
        ("The city's notes do not say what NOR means. SA Zips reads it as \"no report\". The city has not confirmed that reading.",
         "NOR is the city's label for No Official Report. The officer wrote no report and closed the call with a short code."),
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
    print("edited", name)
