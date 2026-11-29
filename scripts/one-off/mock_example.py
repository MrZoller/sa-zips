"""Rewrite the second worked example on the methods mockup from the tables.

The mockup's second example was 78213, chosen by hand. On November 28, 2026, the owner chose a rule: the largest zip
that is one month outside its usual range and past its flag line. For October 2026 that is 78227. This writes that
zip's figures and positions on the mockup, in the mockup's own inline styles, from the pinned tables the tests use.

    python scripts/one-off/mock_example.py
"""

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from sazips import months, sentences  # noqa: E402
from sazips.sentences import rate  # noqa: E402

MOCKUP = ROOT / "design" / "mockups" / "AlmanacMethods.dc.html"
LABEL = "font-family: 'Libre Franklin', Arial, sans-serif; "
MARK = '<div style="position: absolute; left: calc({at}% - 6px); top: 25px; width: 11px; height: 11px; border-radius: 50%; background: #15130F; box-shadow: 0 0 0 2px #F3F0E8"></div>'
UNDER = '<span style="position: absolute; left: {at}%; top: 49px; transform: translateX(-50%); white-space: nowrap; font-weight: 700; color: #15130F">{text}</span>'
FIGURE = "\n".join([
    '<figure style="margin: 0; display: flex; flex-direction: column; gap: 10px; border-top: 1px solid #BDB7A8; padding-top: 12px">',
    '<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; '
    'font-size: 22px; line-height: 1.2">{zip}</span><span style="' + LABEL + 'font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase">{status}</span></div>',
    '<div role="img" aria-label="Number line for {zip}, in offenses a day. The usual range runs from {low} to {high}. The flag line is at {flag}. {month}, at {this}, is below the '
    'flag line, but {last_month}, at {last}, is inside the usual range." style="position: relative; height: 64px; ' + LABEL + 'font-size: 12px; line-height: 1.2; font-weight: 500; color: #4A463D">',
    '<span style="position: absolute; left: 0; top: 0; white-space: nowrap">{line}</span>',
    '<span style="position: absolute; left: {usual_at}%; top: 0; transform: translateX(-50%); white-space: nowrap">{usual}</span>',
    '<div style="position: absolute; left: 0; right: 0; top: 30px; border-top: 1px solid #857F71"></div>',
    '<div style="position: absolute; left: {band_left}%; width: {band_width}%; top: 28px; height: 5px; background: #15130F"></div>',
    '<div style="position: absolute; left: {line_at}%; top: 17px; height: 27px; border-left: 1px solid #15130F"></div>',
    MARK.format(at="{this_at}"), MARK.format(at="{last_at}"), UNDER.format(at="{this_at}", text="{this_said}"), UNDER.format(at="{last_at}", text="{last_said}"),
    "</div>",
    '<p style="margin: 0; font-size: 18px; line-height: 1.45">{said}</p>',
    '<a href="AlmanacBriefTop.dc.html" style="align-self: flex-start; display: flex; align-items: center; min-height: 44px; ' + LABEL + 'font-size: 12px; font-weight: 700; '
    'letter-spacing: 0.06em; text-transform: uppercase">{link}</a>',
    "</figure>"])


def main():
    import test_methods as pinned       # the pinned tables and the page built from them, as the tests hold them

    words = pinned.WORDS
    shown, example = pinned.PAGE["judged"]["examples"][1], pinned.FACTS.one_month
    v, bar = example.verdict, shown["bar"]
    if bar["together"] or v.this.side != "below":
        sys.exit("this script draws a zip below its range whose two months sit apart on the bar")
    text = lambda value: html.escape(value, quote=False)
    figure = FIGURE.format(zip=shown["zip"], status=text(shown["status"]["label"]), low=rate(v.low_per_day), high=rate(v.high_per_day), flag=f"{example.line_per_day:.1f}",
                           month=words.month(v.this.month), this=rate(example.per_day(v.this)), last_month=words.month(v.last.month), last=rate(example.per_day(v.last)),
                           line=text(shown["line"]), usual=text(shown["usual"]), this_said=text(shown["this"]), last_said=text(shown["last"]), said=text(shown["said"]),
                           link=text(shown["link"]["label"]), **{key: bar[key] for key in ("usual_at", "band_left", "band_width", "line_at", "this_at", "last_at")})
    mockup = MOCKUP.read_text()
    figures = list(re.finditer(r"<figure.*?</figure>", mockup, flags=re.S))
    if len(figures) != 2:
        sys.exit(f"expected the mockup's two worked examples, found {len(figures)}")
    second = figures[1]
    MOCKUP.write_text(mockup[:second.start()] + figure + mockup[second.end():])
    print(f"the second example on {MOCKUP.relative_to(ROOT)} is now {shown['zip']}, from the tables for {months.name(pinned.MONTH)}")


if __name__ == "__main__":
    main()
