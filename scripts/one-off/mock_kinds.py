"""One-off, November 26, 2026: list every kind of call under "Is this month unusual?" on both brief mockups.

The 78213 mockup judged seven groups of kinds put together by hand, and the 78239 mockup listed none. Every kind the
city defines is now judged (sazips/kinds.py). This writes the list in its parts (outside, inside, started by officers, too few to judge), each folded after
eight rows, and the 78213 brief's third sentence. Every figure comes from the pinned tables, through the engine.

Run from the repository root:  python scripts/one-off/mock_kinds.py
It can be run again: the list sits between two comments, and a second run replaces what is between them.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sazips import counts, kinds, months, rules, sentences, starts  # noqa: E402

MOCKS = Path("design/mockups")
MONTH, FIRST = "2026-10", "2023-01"
WORDS = sentences.Words.load("en")
UI = WORDS.raw("ui.brief.kinds")
TYPES = counts.load_types("tests/fixtures/types-2026-11-25/worked-examples.csv", "calls")
BY_OFFICERS = starts.load("tests/fixtures/calls-2026-11-25/starts.csv").by_officers(months.span(months.shift(MONTH, -11), MONTH))
OPEN, CLOSE = "<!-- kinds of call: written by scripts/one-off/mock_kinds.py -->", "<!-- end of kinds of call -->"

SANS = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
HEAD = 'margin: 8px 0 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 20px; line-height: 1.2'
NOTE = '<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">{}</p>'
BUTTON = ('<div style="display: flex"><button type="button" aria-expanded="false" style="display: flex; align-items: center; min-height: 44px; padding: 0; '
          "border: 0; background: transparent; cursor: pointer; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; "
          'letter-spacing: 0.06em; text-transform: uppercase; text-decoration: underline; color: #15130F">{}</button></div>')
RING = '<span aria-hidden="true" style="flex: none; width: 11px; height: 11px; border-radius: 50%; border: 2px solid #15130F; box-sizing: border-box"></span>'
# The status marker: a red circle for unusually high, a navy square for unusually low, a solid ink circle for outside but not flagged.
MARK = {rules.HIGH: "border-radius: 50%; background: #C8321A", rules.LOW: "background: #1E3A5F",
        rules.ABOVE: "border-radius: 50%; background: #15130F", rules.BELOW: "border-radius: 50%; background: #15130F"}


def row(kind) -> str:
    v = kind.verdict
    name = f'<span style="font-size: 18px">{WORDS.call(kind.name)["label"]}</span>'
    if v.status in MARK:   # called out: the site's words for it, under the name
        said = sentences.capital(v.words)
        name = (f'<span style="display: flex; flex-direction: column; gap: 3px">{name}<span style="display: flex; align-items: center; gap: 7px; {SANS}">'
                f'<span aria-hidden="true" style="flex: none; width: 9px; height: 9px; {MARK[v.status]}"></span>{said}</span></span>')
    return ('<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px; padding: 10px 0; border-bottom: 1px solid #BDB7A8">'
            f'{name}<span style="display: flex; align-items: baseline; gap: 10px"><span style="{SANS}; white-space: nowrap">usual {v.this.usual_low:,} to {v.this.usual_high:,}</span>'
            f'<span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 22px; line-height: 1; min-width: 30px; text-align: right">{v.this.count:,}</span></span></div>')


def part(heading: str, listed: list, note: str | None = None, ring: bool = False) -> list:
    if not listed:
        return []
    head = (f'<h3 style="display: flex; align-items: center; gap: 9px; {HEAD}">{RING}{heading}</h3>' if ring else f'<h3 style="{HEAD}">{heading}</h3>')
    out = [head, '<div style="display: flex; flex-direction: column; border-top: 1px solid #BDB7A8">',
           "\n".join(row(kind) for kind in listed[:sentences.FOLD]), "</div>"]
    if len(listed) > sentences.FOLD:
        out.append(BUTTON.format(WORDS.line("brief.kinds.fold.show", count=WORDS.count(len(listed))).text))
    if note:
        out.append(NOTE.format(note))
    return out


def the_list(zip_code: str):
    listed = kinds.judge(TYPES, zip_code, MONTH, FIRST, BY_OFFICERS)
    out = [OPEN]
    out += part(UI["outside"], listed.outside)
    out += part(UI["inside"], listed.inside)
    out += part(UI["officers"], listed.officers, UI["officers_note"])
    out += part(UI["few"], listed.few, UI["few_note"], ring=True)
    out.append(CLOSE)
    said = sentences.kinds(WORDS, [(WORDS.call(kind.name)["said"], kind.verdict) for kind in listed.judged]).text
    return "\n".join(out), said


def place(text: str, block: str, first_time) -> str:
    """Put the list between its two comments, or, the first time, where `first_time` says."""
    if OPEN in text:
        return text[:text.index(OPEN)] + block + text[text.index(CLOSE) + len(CLOSE):]
    return first_time(text, block)


def main():
    # 78213: the list replaces the seven groups, and the third of the five sentences is the engine's.
    path = MOCKS / "AlmanacBrief.dc.html"
    text = path.read_text()
    block, said = the_list("78213")

    def over_the_groups(text, block):
        start = text.index(f'<h3 style="{HEAD}">Inside the usual range</h3>')
        end = text.index("</section>", start)
        return text[:start] + block + "\n" + text[end:]
    text = place(text, block, over_the_groups)
    old = "No kind of call stood out. All five kinds with enough calls to judge were inside their usual range."
    if old in text:
        assert text.count(old) == 1
        text = text.replace(old, said)
    assert text.count(said) == 1, said
    path.write_text(text)

    # 78239: the mockup listed no kinds at all. The list goes at the end of its section on police calls.
    path = MOCKS / "AlmanacBriefSmall.dc.html"
    text = path.read_text()
    block, _ = the_list("78239")

    def after_the_chart(text, block):
        end = text.index("</section>", text.index(">Police calls<"))
        return text[:end] + block + "\n" + text[end:]
    text = place(text, block, after_the_chart)
    # Its footer said "too few to judge" applied to reported crime and not to calls. The list now marks most kinds of call so.
    old, new = "Here it applies to reported crime, not to calls.", "Here that covers reported crime and most single kinds of call, not calls as a whole."
    if old in text:
        text = text.replace(old, new)
    assert text.count(new) == 1
    path.write_text(text)


if __name__ == "__main__":
    main()
